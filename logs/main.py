from fastapi import FastAPI, Request, HTTPException
from sse_starlette.sse import EventSourceResponse
from logs.storage import storage
import json
import time
from pydantic import BaseModel, Field
from typing import Optional, Literal

app = FastAPI(title="HIAS Truth Layer - Logging Service")

# ── Phase 1: Schema Lock ─────────────────────────────────────────────────────
class EventSchema(BaseModel):
    trace_id: str
    user_id: str
    method: str
    decision: str
    timestamp: float = Field(default_factory=time.time)
    source: Literal["CONTROLLER", "MANUAL", "DEVICE"]
    device_id: Optional[str] = None


# ── /events ───────────────────────────────────────────────────────────────────
@app.post("/events")
async def capture_event(request: Request):
    """Capture and validate an access-control event."""
    try:
        event_data = await request.json()
    except Exception:
        # Phase 6: invalid JSON body
        storage.append_event(
            {"raw_data": "malformed_json", "error": "Could not parse request body"},
            event_type="INVALID_INPUT_FAILURE"
        )
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    # Phase 1: schema validation
    try:
        validated = EventSchema(**event_data)

        # Phase 2: controller-specific decision check
        if validated.source == "CONTROLLER":
            if validated.decision not in ["ALLOW", "DENY", "MANUAL_OVERRIDE"]:
                pass  # still logged; policy enforcement is upstream

        stored = storage.append_event(validated.dict(), event_type="LOG_EVENT")
        return {"status": "success", "event_hash": stored["hash"]}

    except Exception as e:
        # Phase 6: schema validation failure
        storage.append_event(
            {"raw_body": event_data, "error": str(e)},
            event_type="SCHEMA_VALIDATION_FAILURE"
        )
        raise HTTPException(status_code=400, detail=f"Schema validation failed: {str(e)}")


# ── /events/relay ─────────────────────────────────────────────────────────────
@app.post("/events/relay")
async def capture_relay_trigger(request: Request):
    """
    Phase 3 – Relay Execution Logging.
    event_type : RELAY_TRIGGERED
    Required   : trace_id, device_id
    """
    try:
        data = await request.json()
        if "trace_id" not in data or "device_id" not in data:
            raise ValueError("Missing trace_id or device_id")

        stored = storage.append_event(data, event_type="RELAY_TRIGGERED")
        return {"status": "success", "event_hash": stored["hash"]}

    except Exception as e:
        # Phase 6: relay failure
        storage.append_event({"error": str(e)}, event_type="RELAY_LOG_FAILURE")
        raise HTTPException(status_code=400, detail=str(e))


# ── /events/stream ────────────────────────────────────────────────────────────
@app.get("/events/stream")
async def stream_events():
    """Phase 4 – SSE endpoint; one asyncio.Queue per listener, no drops."""
    async def event_generator():
        async for event in storage.subscribe():
            yield {"event": "message", "data": json.dumps(event)}

    return EventSourceResponse(event_generator())


# ── /logs/health ──────────────────────────────────────────────────────────────
@app.get("/logs/health")
async def health_check():
    """Phase 5 – returns total events + full SHA-256 chain integrity status."""
    return storage.get_health()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
