# Architecture & privacy boundaries

## Runtime

The Python process serves both the static dashboard and a same-origin JSON API. SQLite stores session, metric, event, preference, and recommendation records. The LinUCB matrix state is stored separately as local JSON and atomically replaced after updates.

```text
getUserMedia (permission only after click)
  └─ Browser video element → MediaPipe FaceLandmarker → selected landmarks
       ├─ Face contour drawing (optional)
       ├─ EAR / MAR / rolling blink and sustained-mouth features
       └─ POST /api/fatigue/predict: derived scalar metrics only
              ├─ conservative transparent scorer
              ├─ active-session metric/event rows
              └─ dashboard response

Dashboard ─ REST API / WebSocket ─ FastAPI ─ SQLAlchemy ─ SQLite
                                      └───── LinUCB ─ data/linucb.json
```

## Responsibilities

- `frontend/js/app.js`: permission flow, local MediaPipe initialization, camera loop (about 8 fps), geometry, optional calibration, drawing and UI.
- `backend/app/detection`: geometry helpers, temporal blink aggregation, optional OpenCV solvePnP helper, and explicitly heuristic scoring.
- `backend/app/models`: optional model loader and dataset-provided training function; no model artifact is shipped.
- `backend/app/recommendation`: action descriptions, safe initial defaults, LinUCB and local persistent state.
- `backend/app/database.py`: SQLAlchemy models and SQLite/PostgreSQL URL setting.
- `backend/app/main.py`: HTTP/WebSocket routes and request validation.

## Privacy / threat boundary

Camera frames, video, and raw landmark arrays are not posted to the backend or written to disk. A browser downloads MediaPipe runtime/model assets from configured third-party URLs; this is a separate network request from video and should be considered during deployment. The API stores only derived scalars and metadata in a local SQLite database while a session is active. Local data deletion removes persisted session records and preferences, but does not clear browser cache or downloaded MediaPipe assets.

This is a local single-user development application. There is no authentication, CSRF protection, user ownership boundary, or production threat model. Do not bind it to an untrusted network or expose it publicly without hardening. Do not use it for medical diagnosis, employment decisions, identity recognition, driving-safety decisions, or surveillance.
