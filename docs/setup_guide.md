# Local setup

1. Install Python 3.10 or newer.
2. Create and activate an isolated environment: `python -m venv .venv` and `source .venv/bin/activate` (Windows: `.venv\\Scripts\\activate`).
3. Install application/test dependencies: `pip install -r requirements.txt`.
4. Launch from the repository root: `uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000`.
5. Open `http://localhost:8000`. Camera permission is requested only after clicking **Start monitoring**. Browser permission and network access to the configured MediaPipe asset URLs are required for face landmarks.
6. Run automated tests: `PYTHONPATH=backend pytest backend/tests -q`.

## Configuration

- `AURA_DATABASE_URL`: SQLAlchemy URL; defaults to local `aura.db`.
- `AURA_BANDIT_PATH`: recommendation state path; defaults to `data/linucb.json`.
- Model training additions: `pip install -r backend/requirements-training.txt`.

No webcam device is needed for automated tests. A physical camera run was not part of the verified test environment. If MediaPipe cannot load, the UI surfaces tracking unavailability; no-face frames return an insufficient-data estimate. The application does not create a fake fallback camera feed.

## Data maintenance

Use Settings → Delete all local data to clear database records. SQLite and LinUCB state are ignored by Git. Raw datasets are ignored and must never be committed without checking the license and privacy requirements. The app has no authentication; keep it on a trusted local machine.
