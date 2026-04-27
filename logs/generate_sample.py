"""
generate_sample.py
──────────────────
Run this script directly to seed logs_data/events.jsonl with 10 sample
entries that cover every event_type used in the HIAS Truth Layer.

Usage (from hias9/logs/):
    python generate_sample.py
"""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from storage import storage   # noqa: E402  (local import)

print("Generating sample logs …\n")

# 1. GENESIS is written automatically by LogStorage.__init__()

# 2. Controller – ALLOW
storage.append_event({
    "trace_id": "trace_001",
    "user_id":  "vijay_01",
    "method":   "FACE_ID",
    "decision": "ALLOW",
    "source":   "CONTROLLER",
    "timestamp": time.time(),
}, event_type="LOG_EVENT")

# 3. Controller – DENY
storage.append_event({
    "trace_id": "trace_002",
    "user_id":  "unknown",
    "method":   "FACE_ID",
    "decision": "DENY",
    "source":   "CONTROLLER",
    "timestamp": time.time(),
}, event_type="LOG_EVENT")

# 4. Manual Override
storage.append_event({
    "trace_id": "trace_003",
    "user_id":  "admin",
    "method":   "WEB_UI",
    "decision": "MANUAL_OVERRIDE",
    "source":   "MANUAL",
    "timestamp": time.time(),
}, event_type="LOG_EVENT")

# 5. Relay Triggered  (Phase 3)
storage.append_event({
    "trace_id":  "trace_001",
    "device_id": "relay_north_gate",
    "timestamp": time.time(),
}, event_type="RELAY_TRIGGERED")

# 6. Device / Sensor Event
storage.append_event({
    "trace_id": "trace_004",
    "user_id":  "sensor_01",
    "method":   "PIR",
    "decision": "DETECTED",
    "source":   "DEVICE",
    "timestamp": time.time(),
}, event_type="LOG_EVENT")

# 7. Invalid Input Failure  (Phase 6)
storage.append_event({
    "raw_data": "{'broken': json}",
    "error":    "Expecting property name enclosed in double quotes",
}, event_type="INVALID_INPUT_FAILURE")

# 8. Schema Validation Failure  (Phase 6)
storage.append_event({
    "raw_body": {"user_id": "missing_fields"},
    "error":    "trace_id field required",
}, event_type="SCHEMA_VALIDATION_FAILURE")

# 9. Relay Log Failure  (Phase 6)
storage.append_event({
    "trace_id":  "trace_001",
    "device_id": "relay_north_gate",
    "error":     "Relay timeout",
    "timestamp": time.time(),
}, event_type="RELAY_LOG_FAILURE")

# 10. Controller – ALLOW (second user)
storage.append_event({
    "trace_id": "trace_005",
    "user_id":  "soham_02",
    "method":   "RFID",
    "decision": "ALLOW",
    "source":   "CONTROLLER",
    "timestamp": time.time(),
}, event_type="LOG_EVENT")

print("Done.\n")
health = storage.get_health()
print("Health check:")
for k, v in health.items():
    print(f"  {k}: {v}")
