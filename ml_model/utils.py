"""Shared project paths and device selection helpers."""
from pathlib import Path

import torch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_ROOT = PROJECT_ROOT / "dataset" / "raw" / "genimage"
MANIFEST_DIR = PROJECT_ROOT / "dataset" / "manifests"
DEFAULT_MANIFEST = MANIFEST_DIR / "final_dataset.csv"


def get_device(device="auto"):
    """Resolve an explicit torch device or choose the best available device."""
    if device == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    resolved = torch.device(device)
    if resolved.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available.")
    return resolved
