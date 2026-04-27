# HIAS Truth Layer — Phase 4

Immutable append-only event logging service for the HIAS access-control system.

## Folder Structure

```
hias9/
├── logs/
│   ├── main.py            # FastAPI app (endpoints + schema validation)
│   ├── storage.py         # Append-only log storage with SHA-256 hash chaining
│   ├── generate_sample.py # Seeds 10 sample log entries
│   ├── stress_test.py     # Phase 4 SSE load test (600 events × 5 listeners)
│   ├── requirements.txt   # Python dependencies
│   └── logs_data/
│       └── events.jsonl   # Append-only log file (auto-created)
└── REVIEW_PACKET.md       # Full phase documentation
```

## Quick Start

```bash
pip install -r logs/requirements.txt
uvicorn logs.main:app --host 0.0.0.0 --port 8001 --reload
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | /events | Submit a validated event |
| POST | /events/relay | Log a relay trigger |
| GET  | /events/stream | SSE real-time stream |
| GET  | /logs/health | Health + integrity status |
