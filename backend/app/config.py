from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"
DATABASE_URL = os.getenv("AURA_DATABASE_URL", f"sqlite:///{ROOT / 'aura.db'}")
BANDIT_PATH = os.getenv("AURA_BANDIT_PATH", str(ROOT / "data" / "linucb.json"))
