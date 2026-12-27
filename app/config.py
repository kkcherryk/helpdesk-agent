"""Settings, read from environment variables or .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

PROVIDERS = {
    "openai": {
        "key": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1",
        "llm": "gpt-4.1-mini",
        "guard": "gpt-4.1-mini",
        "stt": "gpt-4o-mini-transcribe",
    },
    "groq": {
        "key": "GROQ_API_KEY",
        "base_url": "https://api.groq.com/openai/v1",
        # Free limits are per model (10 a minute, 100 a day), so the two jobs use two models.
        "llm": "openai/gpt-oss-20b",
        "guard": "qwen/qwen3.8-27b",
        "stt": "whisper-large-v3",
    },
}

PROVIDER = os.getenv("PROVIDER", "groq").lower()
if PROVIDER not in PROVIDERS:
    raise SystemExit(f"PROVIDER must be one of {list(PROVIDERS)}, not {PROVIDER!r}")
_p = PROVIDERS[PROVIDER]

API_KEY = os.getenv(_p["key"], "").strip()
API_KEY_NAME = _p["key"]
BASE_URL = os.getenv("LLM_BASE_URL") or _p["base_url"]
LLM_MODEL = os.getenv("LLM_MODEL") or _p["llm"]
GUARD_MODEL = os.getenv("GUARD_MODEL") or _p["guard"]
STT_MODEL = os.getenv("STT_MODEL") or _p["stt"]

# "edge" is free and needs no key. "openai" uses OPENAI_API_KEY.
TTS_PROVIDER = os.getenv("TTS_PROVIDER", "edge").lower()
TTS_VOICE = os.getenv("TTS_VOICE") or ("alloy" if TTS_PROVIDER == "openai" else "en-IN-NeerjaNeural")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://helpdesk:helpdesk@localhost:5432/helpdesk")
POLICY_DIR = ROOT / "policies"
CHROMA_DIR = Path(os.getenv("CHROMA_DIR") or ROOT / "chroma")
MODEL_CACHE = Path(os.getenv("MODEL_CACHE") or ROOT / ".cache" / "onnx")

MAX_QUESTION_CHARS = 1000
MAX_AUDIO_BYTES = 10 * 1024 * 1024
