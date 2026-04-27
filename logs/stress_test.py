import asyncio
import aiohttp
import json
import time
import uuid

BASE_URL    = "http://127.0.0.1:8001"
NUM_EVENTS  = 600
NUM_LISTENERS = 5


async def listener(listener_id: int, results: dict):
    """Connect to SSE stream and count received events."""
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(f"{BASE_URL}/events/stream") as response:
                count = 0
                async for line in response.content:
                    if line.startswith(b"data: "):
                        data = json.loads(line[6:])
                        if data.get("event_type") != "GENESIS":
                            count += 1
                        if count >= NUM_EVENTS:
                            break
                results[listener_id] = count
        except Exception as e:
            results[listener_id] = f"Error: {e}"


async def sender():
    """Send NUM_EVENTS well-formed access-control events."""
    async with aiohttp.ClientSession() as session:
        for i in range(NUM_EVENTS):
            event = {
                "trace_id":  str(uuid.uuid4()),
                "user_id":   f"user_{i % 10}",
                "method":    "FACE_RECOGNITION",
                "decision":  "ALLOW" if i % 2 == 0 else "DENY",
                "source":    "CONTROLLER",
                "timestamp": time.time(),
            }
            async with session.post(f"{BASE_URL}/events", json=event) as resp:
                if resp.status != 200:
                    print(f"[!] Event {i} failed: {await resp.text()}")
            if i % 100 == 0:
                print(f"  Sent {i}/{NUM_EVENTS} events…")
    print(f"  Done — {NUM_EVENTS} events sent.")


async def main():
    print(f"=== HIAS SSE Stress Test: {NUM_EVENTS} events × {NUM_LISTENERS} listeners ===")
    results = {}

    # Start listeners first
    tasks = [asyncio.create_task(listener(i, results)) for i in range(NUM_LISTENERS)]
    await asyncio.sleep(2)          # let them connect

    t0 = time.time()
    await sender()

    try:
        await asyncio.wait_for(asyncio.gather(*tasks), timeout=20)
    except asyncio.TimeoutError:
        print("[!] Timeout — cancelling remaining listeners")
        for t in tasks:
            t.cancel()

    elapsed = time.time() - t0
    print(f"\n--- Results (elapsed {elapsed:.2f}s) ---")
    for lid, count in results.items():
        status = "✓" if isinstance(count, int) and count >= NUM_EVENTS else "✗"
        print(f"  Listener {lid}: {count} events  {status}")

    all_ok = all(isinstance(c, int) and c >= NUM_EVENTS for c in results.values())
    print("\nSUCCESS ✓" if all_ok and len(results) == NUM_LISTENERS else "\nFAILURE ✗ — some events were missed")


if __name__ == "__main__":
    asyncio.run(main())
