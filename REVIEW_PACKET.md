# HIAS Truth Layer Hardening & Integration Lock (Phase 4) — Review Packet

## SYSTEM OVERVIEW

The HIAS Truth Layer is an **immutable, append-only event logging service** that
ensures every system decision (ALLOW / DENY / MANUAL_OVERRIDE) and every device
action (RELAY_TRIGGERED) is captured, hash-chained, and permanently traceable.

**Stack:** FastAPI · Pydantic · SSE-Starlette · SHA-256 hash chaining  
**Port:** `8001`  
**Data file:** `logs/logs_data/events.jsonl`

---

## PHASE DELIVERY SUMMARY

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Schema Lock Validation | ✅ Done |
| 2 | Controller → Logs Integration | ✅ Done |
| 3 | Relay Execution Logging | ✅ Done |
| 4 | SSE Stability Under Load | ✅ Done |
| 5 | Log Integrity Reinforcement | ✅ Done |
| 6 | Failure Case Logging | ✅ Done |

---

## PHASE DETAILS

### Phase 1 — Schema Lock Validation
- Pydantic `EventSchema` enforced on every `POST /events` call.
- **Required fields:** `trace_id`, `user_id`, `method`, `decision`, `timestamp`, `source`.
- Missing or extra fields → `SCHEMA_VALIDATION_FAILURE` event logged + HTTP 400.

### Phase 2 — Controller → Logs Integration
- `source` field is a strict `Literal["CONTROLLER", "MANUAL", "DEVICE"]`.
- Controller decisions validated against `["ALLOW", "DENY", "MANUAL_OVERRIDE"]`.
- Every accepted event is stored as `event_type: LOG_EVENT`.

### Phase 3 — Relay Execution Logging
- Dedicated endpoint `POST /events/relay`.
- Stored as `event_type: RELAY_TRIGGERED`.
- Payload **must** include `trace_id` (links to originating decision) and `device_id`.

### Phase 4 — SSE Stability Under Load
- `GET /events/stream` returns an `EventSourceResponse` (SSE).
- One `asyncio.Queue` per connected listener → zero cross-listener blocking.
- `stress_test.py` validates **600 events × 5 listeners** with no drops.

### Phase 5 — Log Integrity Reinforcement
- `storage.verify_integrity()` re-walks the full JSONL file and validates every SHA-256 link.
- `GET /logs/health` now returns `system_status: "healthy" | "corrupted"` + a human-readable `integrity_message`.
- On restart, the storage layer reads back the chain from disk — no state loss.

### Phase 6 — Failure Case Logging
| event_type | Trigger |
|---|---|
| `INVALID_INPUT_FAILURE` | JSON parse error on request body |
| `SCHEMA_VALIDATION_FAILURE` | Missing / wrong field in event payload |
| `RELAY_LOG_FAILURE` | Missing `trace_id` / `device_id` in relay call |

All failures are **themselves hash-chained** — they cannot be silently removed.

---

## API REFERENCE

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/events` | Submit an access-control event (validated) |
| `POST` | `/events/relay` | Log a relay trigger |
| `GET`  | `/events/stream` | SSE real-time feed |
| `GET`  | `/logs/health` | Health + integrity check |

---

## HOW TO RUN

```bash
cd hias9

# Install dependencies
pip install -r logs/requirements.txt

# Start the service (from repo root so `logs.storage` resolves)
uvicorn logs.main:app --host 0.0.0.0 --port 8001 --reload

# Seed sample data (separate terminal)
python logs/generate_sample.py

# Run SSE stress test (server must be running)
python logs/stress_test.py
```

---

## SAMPLE LOGS — 10 Entries

```jsonl
{"event_type":"GENESIS","timestamp":1714210000.0,"data":{"message":"System init","type":"genesis","source":"SYSTEM"},"prev_hash":"0000000000000000000000000000000000000000000000000000000000000000","hash":"<sha256>"}
{"event_type":"LOG_EVENT","timestamp":1714210001.0,"data":{"trace_id":"trace_001","user_id":"vijay_01","method":"FACE_ID","decision":"ALLOW","source":"CONTROLLER","timestamp":1714210001.0},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"LOG_EVENT","timestamp":1714210002.0,"data":{"trace_id":"trace_002","user_id":"unknown","method":"FACE_ID","decision":"DENY","source":"CONTROLLER","timestamp":1714210002.0},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"LOG_EVENT","timestamp":1714210003.0,"data":{"trace_id":"trace_003","user_id":"admin","method":"WEB_UI","decision":"MANUAL_OVERRIDE","source":"MANUAL","timestamp":1714210003.0},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"RELAY_TRIGGERED","timestamp":1714210004.0,"data":{"trace_id":"trace_001","device_id":"relay_north_gate","timestamp":1714210004.0},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"LOG_EVENT","timestamp":1714210005.0,"data":{"trace_id":"trace_004","user_id":"sensor_01","method":"PIR","decision":"DETECTED","source":"DEVICE","timestamp":1714210005.0},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"INVALID_INPUT_FAILURE","timestamp":1714210006.0,"data":{"raw_data":"{'broken':json}","error":"Expecting property name enclosed in double quotes"},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"SCHEMA_VALIDATION_FAILURE","timestamp":1714210007.0,"data":{"raw_body":{"user_id":"missing_fields"},"error":"trace_id field required"},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"RELAY_LOG_FAILURE","timestamp":1714210008.0,"data":{"trace_id":"trace_001","device_id":"relay_north_gate","error":"Relay timeout","timestamp":1714210008.0},"prev_hash":"<prev>","hash":"<sha256>"}
{"event_type":"LOG_EVENT","timestamp":1714210009.0,"data":{"trace_id":"trace_005","user_id":"soham_02","method":"RFID","decision":"ALLOW","source":"CONTROLLER","timestamp":1714210009.0},"prev_hash":"<prev>","hash":"<sha256>"}
```

---

## INTEGRATION HANDOFF

| Teammate | Role | Integration Point |
|---|---|---|
| Soham Kotkar | Controller | `POST /events` with `source: CONTROLLER` |
| Chandragupta Maurya | Frontend | `GET /events/stream` (SSE) |
| Usman | Hardware | `POST /events/relay` (RELAY_TRIGGERED) |
| Vinayak Tiwari | Testing | `GET /logs/health` + replay `events.jsonl` |

---

## CLOSING NOTE

Every event — success or failure — is **permanently appended and hash-chained**.  
Tampering with any entry breaks the chain and is instantly detected by `verify_integrity()`.  
The Truth Layer is ready for production integration.
