"""API settings (override via environment variables)."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# MODEL_PATH = Path(os.environ.get("MODEL_PATH", PROJECT_ROOT / "models" / "fusion" / "best.pth"))
MODEL_PATH = Path(
    os.environ.get(
        "MODEL_PATH",
        str(PROJECT_ROOT / "models" / "genimage_resnet50_real" / "best.pth")
    )
)
HISTORY_DB_PATH = Path(os.environ.get("HISTORY_DB_PATH", PROJECT_ROOT / "data" / "verity_history.sqlite3"))
DEVICE = os.environ.get("DEVICE", "auto")
MAX_UPLOAD_MB = float(os.environ.get("MAX_UPLOAD_MB", 10))
MAX_UPLOAD_BYTES = int(MAX_UPLOAD_MB * 1024 * 1024)
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MIN_DIMENSION = 32
MAX_PIXELS = 50_000_000  # decompression-bomb guard
MODEL_CONFIDENCE_THRESHOLD = float(os.environ.get("MODEL_CONFIDENCE_THRESHOLD", 0.65))
if not 0.0 <= MODEL_CONFIDENCE_THRESHOLD <= 1.0:
    raise ValueError("MODEL_CONFIDENCE_THRESHOLD must be between 0 and 1.")
CORS_ORIGINS = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")
FRONTEND_DIR = PROJECT_ROOT / "frontend" / "dist"
