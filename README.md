# AURA — AI Fatigue Indicators & Wellness Studio

AURA is a local-first wellness application that turns webcam-derived facial movement signals into **transparent, non-diagnostic indicators** and optional break suggestions. It combines a browser-based MediaPipe Face Landmarker, a FastAPI/SQLite backend, an explainable heuristic baseline, and a persistent LinUCB recommendation prototype.

> **Honest model status:** This repository does not contain a trained LightGBM classifier or a validated fatigue dataset. The running application uses a documented hand-authored heuristic, not machine learning, and therefore makes no accuracy, sensitivity, or ROC-AUC claims. Its score is an experimental indicator, not a clinical measurement or a determination of alertness. Do not use AURA to decide whether it is safe to drive or operate equipment.

## Problem and proposed solution

Sustained screen work can make it easy to miss personal cues to pause. AURA provides an opt-in way to inspect short-term eye, mouth, and face-position signals alongside local session summaries. It aims to encourage self-awareness—not to surveil, diagnose, evaluate workers, or replace rest or medical advice.

## Objectives and features

- Explicit user-started webcam access; local browser-side face landmark inference and optional overlays.
- Left/right EAR, rolling blink events/rate, sustained mouth-opening/yawn proxy, and a 2D face-position proxy.
- Optional personal EAR baseline calibration; low-quality/no-face frames produce insufficient data, not a fabricated score.
- Bounded fatigue-indicator heuristic with per-feature contributions and quality label.
- LinUCB action selection and explicit helpful/not-helpful/skipped/completed feedback; state persists locally.
- Start/end sessions, metric/event history, simple trends, CSV export, settings, dark theme, and local-data deletion.
- FastAPI REST endpoints plus a WebSocket endpoint for derived metrics.
- Video and facial landmark arrays are never sent to the API or stored. Derived summary metrics are stored in the local SQLite DB while a session is active.

## Technology

Python 3.10+; FastAPI; Uvicorn; SQLAlchemy; SQLite; NumPy; Pydantic; pytest; HTML/CSS/ES modules; Chart.js; MediaPipe Tasks Vision (browser). Optional model development uses pandas, scikit-learn, and LightGBM. The camera itself is accessed through the browser WebRTC permission flow.

## Architecture

```text
Browser camera → MediaPipe Face Landmarker → local EAR / MAR / temporal features
                                                ↓ derived numbers only
Static dashboard ← same-origin FastAPI ← scoring / SQLAlchemy / SQLite
                                      ↘ persistent LinUCB recommendation state
```

See [architecture](docs/architecture.md), [setup](docs/setup_guide.md), [API](docs/api_documentation.md), and [model notes](docs/model_documentation.md).

## Signal methodology

**EAR** uses six eye contour points and the common ratio `(d(p2,p6) + d(p3,p5)) / (2 × d(p1,p4))`, computed separately for each eye. A calibration action collects 40 valid observations; its 65th-percentile baseline is multiplied by 0.72 and bounded to a conservative threshold range. Calibration is optional and can fail if face tracking is poor.

**Blink tracking** is timestamp-based, rolling over 60 seconds, and ignores long closures as repeated blinks. **MAR** is a ratio of three vertical mouth distances to mouth width. A sustained mouth opening for 1.2 seconds is tracked as a possible yawn indicator; it is not a confirmed yawn. Head-position output is a coarse 2D face-landmark proxy, **not** a validated 3D pose measurement.

## Indicator and model status

The current scoring code (`backend/app/detection/fatigue_detector.py`) combines bounded contributions for eye closure, blink pattern, mouth opening/yawn proxy, and head-position proxy. The result is a weighted score from 0–100; it does not produce a calibrated probability or confidence. If a face or EAR is unavailable, the score is null. Sampling quality is described as `limited` or `good`; these are engineering labels, not sensor certification.

The optional training function accepts a user-supplied labeled CSV and can split by subject ID to reduce leakage. No data is included, acquired, or represented as appropriate for a particular use. Dataset license, label definitions, and participant consent must be checked by the researcher. No trained model, evaluation report, accuracy figure, or application screenshot is fabricated or included. Instructions and supported evaluation outputs are in [model documentation](docs/model_documentation.md).

## LinUCB recommendations

LinUCB uses an 8-element bounded context vector and 8 suggestions. Prior to any feedback it returns a conservative contextual default. After explicit feedback, per-action matrices/vectors are updated and saved to `data/linucb.json`. Rewards represent a preference signal only (helpful `+1`, not helpful `-1`, completed `+0.3`, skipped `0`); completing a suggestion does **not** prove fatigue improved.

## Project structure

```text
backend/app/       FastAPI service, detection geometry/scoring, model utilities, bandit, persistence
backend/tests/     Unit and API tests
frontend/          Single responsive dashboard (overview, monitor, insights, history, coach, settings)
dataset/           Dataset policy; raw/processed files are ignored
trained_models/    Model status and training caveat
reports/           Reserved for user-generated reports
screenshots/       No screenshots are included until captured from a running application
notebooks/         Reserved for real-data analysis; no fabricated notebook results
 docs/             Architecture, API, model and setup guides
```

## Install and run

Python 3.10+ is recommended. From the repository root:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000>. The webcam requires a secure browser context; localhost is considered secure. Press **Start monitoring** and grant camera permission. The first start loads MediaPipe Tasks Vision code and model assets from their configured CDN/model host; if unavailable, the dashboard reports tracking failure and does not estimate fatigue. Video is still processed locally and is not uploaded. The backend Swagger UI is at `/docs`.

Optional dependencies for model training: `pip install -r backend/requirements-training.txt`. OpenCV-based Python `solvePnP` helper dependencies are optional; the present frontend reports only a coarse position proxy.

For local configuration use `AURA_DATABASE_URL` and `AURA_BANDIT_PATH`. Defaults are `aura.db` and `data/linucb.json` in the repository. Both are git-ignored. The application is designed for a single local user; it has no login/authentication and should not be exposed to the public internet.

## Test

```bash
PYTHONPATH=backend pytest backend/tests -q
```

Automated coverage includes EAR/MAR geometry, blink timing, temporal aggregation, no-face behavior, heuristic output, LinUCB update/persistence, calibration validation, session lifecycle, API status, metrics, and local cleanup. It does not require a physical webcam or downloaded MediaPipe assets. No physical webcam was available for this repository validation.

## API overview

See [API documentation](docs/api_documentation.md). Implemented routes include health/status, session start/end/list/detail, derived fatigue metric ingestion/current state/history, calibration lifecycle, event and analytics summaries, recommendation selection/history/feedback, settings, data deletion, JSON/CSV report response, and `/ws/monitoring`.

## Reports and visuals

CSV session-history export is available in the UI. The backend report endpoint returns JSON or CSV. PDF generation is not implemented. No screenshot is checked in: a screenshot should be captured from a running version on a real target device rather than invented. Charts render actual local metrics and show empty states when no data exists.

## Limitations and future work

- No labeled dataset, trained LightGBM model, independent evaluation, or validated fatigue ground truth is provided.
- Browser MediaPipe model/runtime downloads are third-party assets; avoid offline/air-gapped use unless reviewed assets are hosted locally. Webcam frames themselves stay in-browser.
- Current head pose is a rough 2D proxy; fatigue scoring weights and cutoffs are unvalidated.
- Single local profile, no authentication, no multi-user ownership, PostgreSQL migration testing, or production hardening.
- No browser notifications/voice/sound, PDF report, robust yawn event ledger, formal continuous-event alert manager, or actual user-specific break-history learning.
- LinUCB is an educational prototype; safety-critical or clinical recommendations are outside its scope.
- Future work should begin with ethically obtained, licensed, subject-diverse labels; preregistered validation, calibration, robustness testing across lighting/glasses/skin tones/cameras, and privacy/security review before making performance claims.

## Author and license

AURA is an independent portfolio project. Add your author profile/contact details before publication. Licensed under the MIT License; see [LICENSE](LICENSE).
