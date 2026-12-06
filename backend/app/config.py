import os
from pathlib import Path
from dotenv import load_dotenv

# Explicitly load .env from project root (p2p-risk-audit-agent/.env)
ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
BACKEND_ENV = Path(__file__).resolve().parents[1] / ".env"

if ROOT_ENV.exists():
    load_dotenv(dotenv_path=ROOT_ENV, override=True)
elif BACKEND_ENV.exists():
    load_dotenv(dotenv_path=BACKEND_ENV, override=True)
else:
    load_dotenv(override=True)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/p2p_audit")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()

if not GOOGLE_API_KEY:
    raise ValueError(
        f"GOOGLE_API_KEY is missing or empty! Checked: {ROOT_ENV} and {BACKEND_ENV}"
    )
