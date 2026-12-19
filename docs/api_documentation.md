# API reference

The interactive OpenAPI reference is available at `/docs`. The dashboard calls these same-origin endpoints. API responses contain derived metrics and metadata, not webcam frames.

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/health` | Service and explicit model-status disclosure |
| POST | `/api/sessions/start` | Start one local session; conflict if another is active |
| POST | `/api/sessions/end` | End active session and calculate duration |
| GET | `/api/sessions` | Recent session records |
| GET | `/api/sessions/{session_id}` | One session with events |
| GET | `/api/monitoring/status` | Current process monitoring state |
| POST | `/api/fatigue/predict` | Accept derived scalar features and return heuristic estimate |
| GET | `/api/fatigue/current` | Latest estimate and feature payload |
| GET | `/api/analytics/overview` | Counts, monitoring time, session averages, recent events |
| GET | `/api/analytics/daily` | Timestamped scalar history for visualization |
| GET | `/api/analytics/events` | Recent event metadata |
| POST | `/api/calibration/start` | Begin client-side calibration workflow |
| POST | `/api/calibration/complete` | Validate at least 10 valid EAR samples and set threshold |
| GET | `/api/calibration/status` | Current calibration metadata |
| GET | `/api/recommendations/current` | Select and record a contextual suggestion |
| GET | `/api/recommendations/history` | Recent suggestions and feedback state |
| POST | `/api/recommendations/feedback` | Submit `helpful`, `not_helpful`, `skipped`, or `completed` once |
| GET / PUT | `/api/settings` | Read/write allowlisted local preferences |
| DELETE | `/api/data` | Delete all local DB records and reset process session state |
| POST | `/api/reports/generate` | Download JSON or CSV response using `{"format":"json"}` or `{"format":"csv"}` |
| WS | `/ws/monitoring` | Receive JSON scalar feature payloads; send estimate response |

`POST /api/fatigue/predict` fields include `ear`, `left_ear`, `right_ear`, `mar`, `blink_rate_per_minute`, `yawning_frequency_per_minute`, `eye_closure_duration`, `head_pitch`, `head_yaw`, `head_roll`, `ear_threshold`, `face_detected`, and `sample_count`. No-face data should set `face_detected: false` and EAR to null. The score is heuristic only. The service's current CORS policy allows local development origins only; production deployments need a deliberate origin/auth policy.

PDF reporting, fully separate calibration ownership, authenticated user IDs, event-type filtering, and full model-serving routes are not currently implemented.
