from __future__ import annotations

from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()


ROOT = Path(__file__).resolve().parent
ASSET_STYLESHEET = ROOT / "styles.css"
LOG_DIR = ROOT / "logs"
LOG_PATH = LOG_DIR / "session_logs.csv"

APP_TITLE = "The Other You"
APP_TAGLINE = "a playful identity machine for debate, inversion, and weirdly specific advice"

DEFAULT_MODEL_NAME = os.getenv("MODEL_NAME", "local-demo")
MODAL_ENDPOINT_URL = os.getenv("MODAL_ENDPOINT_URL", "").strip()
MODAL_API_KEY = os.getenv("MODAL_API_KEY", "").strip()
USE_CACHE = os.getenv("USE_CACHE", "true").lower() in {"1", "true", "yes", "on"}
DEBUG = os.getenv("DEBUG", "false").lower() in {"1", "true", "yes", "on"}


def load_css() -> str:
    return ASSET_STYLESHEET.read_text(encoding="utf-8")

