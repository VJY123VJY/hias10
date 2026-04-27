"""
test_api.py
───────────
Fires correctly-formed requests at the running HIAS Truth Layer service
and prints pass/fail for every scenario.

Usage (server must be running on port 8001):
    python logs/test_api.py
"""
import urllib.request
import urllib.error
import json
import time
import uuid

BASE = "http://127.0.0.1:8001"
PASS = "✅ PASS"
FAIL = "❌ FAIL"

def post(path, payload=None, raw_bytes=None, content_type="application/json"):
    url  = BASE + path
    data = raw_bytes if raw_bytes is not None else json.dumps(payload).encode()
    req  = urllib.request.Request(url, data=data,
                                   headers={"Content-Type": content_type},
                                   method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

def get(path):
    req = urllib.request.Request(BASE + path)
    with urllib.request.urlopen(req) as r:
        return r.status, json.loads(r.read())

results = []

# ── Phase 1 + 2: valid CONTROLLER ALLOW event ────────────────────────────────
print("\n1. Valid CONTROLLER event (ALLOW)")
code, body = post("/events", {
    "trace_id": str(uuid.uuid4()),
    "user_id":  "vijay_01",
    "method":   "FACE_ID",
    "decision": "ALLOW",
    "source":   "CONTROLLER",
    "timestamp": time.time()
})
ok = code == 200 and "event_hash" in body
print(f"   {PASS if ok else FAIL}  HTTP {code}  →  {body}")
results.append(ok)

# ── Phase 2: valid CONTROLLER DENY event ─────────────────────────────────────
print("\n2. Valid CONTROLLER event (DENY)")
code, body = post("/events", {
    "trace_id": str(uuid.uuid4()),
    "user_id":  "intruder",
    "method":   "RFID",
    "decision": "DENY",
    "source":   "CONTROLLER",
    "timestamp": time.time()
})
ok = code == 200 and "event_hash" in body
print(f"   {PASS if ok else FAIL}  HTTP {code}  →  {body}")
results.append(ok)

# ── Phase 2: MANUAL_OVERRIDE event ───────────────────────────────────────────
print("\n3. MANUAL_OVERRIDE event")
code, body = post("/events", {
    "trace_id": str(uuid.uuid4()),
    "user_id":  "admin",
    "method":   "WEB_UI",
    "decision": "MANUAL_OVERRIDE",
    "source":   "MANUAL",
    "timestamp": time.time()
})
ok = code == 200 and "event_hash" in body
print(f"   {PASS if ok else FAIL}  HTTP {code}  →  {body}")
results.append(ok)

# ── Phase 3: RELAY_TRIGGERED ──────────────────────────────────────────────────
print("\n4. Relay trigger (POST /events/relay)")
tid = str(uuid.uuid4())
code, body = post("/events/relay", {
    "trace_id":  tid,
    "device_id": "relay_north_gate",
    "timestamp": time.time()
})
ok = code == 200 and "event_hash" in body
print(f"   {PASS if ok else FAIL}  HTTP {code}  →  {body}")
results.append(ok)

# ── Phase 1 / Phase 6: missing required fields → 400 ─────────────────────────
print("\n5. Missing fields → expect 400 SCHEMA_VALIDATION_FAILURE")
code, body = post("/events", {"user_id": "no_trace_id"})
ok = code == 400
print(f"   {PASS if ok else FAIL}  HTTP {code}  (correctly rejected)")
results.append(ok)

# ── Phase 6: malformed JSON → 400 ────────────────────────────────────────────
print("\n6. Malformed JSON body → expect 400 INVALID_INPUT_FAILURE")
code, body = post("/events", raw_bytes=b"not json at all {{")
ok = code == 400
print(f"   {PASS if ok else FAIL}  HTTP {code}  (correctly rejected)")
results.append(ok)

# ── Phase 6: relay missing device_id → 400 ───────────────────────────────────
print("\n7. Relay missing device_id → expect 400 RELAY_LOG_FAILURE")
code, body = post("/events/relay", {"trace_id": str(uuid.uuid4())})
ok = code == 400
print(f"   {PASS if ok else FAIL}  HTTP {code}  (correctly rejected)")
results.append(ok)

# ── Phase 5: health + integrity check ────────────────────────────────────────
print("\n8. Health check (integrity verification)")
code, body = get("/logs/health")
ok = code == 200 and body.get("system_status") == "healthy"
print(f"   {PASS if ok else FAIL}  HTTP {code}  →  {body}")
results.append(ok)

# ── Summary ───────────────────────────────────────────────────────────────────
passed = sum(results)
total  = len(results)
print(f"\n{'='*50}")
print(f"  Result: {passed}/{total} tests passed")
print(f"{'='*50}\n")
