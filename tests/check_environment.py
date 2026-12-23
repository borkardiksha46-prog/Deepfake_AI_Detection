"""python tests/check_environment.py  -> prints versions and CUDA status (also saved to environment_report.txt)"""
import sys
from pathlib import Path

lines = [f"Python: {sys.version.split()[0]}"]
for mod in ("torch", "torchvision", "numpy", "pandas", "PIL", "cv2", "sklearn", "scipy", "matplotlib", "fastapi", "uvicorn"):
    try:
        m = __import__(mod)
        lines.append(f"{mod}: {getattr(m, '__version__', 'ok')}")
    except ImportError:
        lines.append(f"{mod}: MISSING  (pip install -r requirements.txt)")
try:
    import torch
    lines.append(f"GPU available: {torch.cuda.is_available()}" + (f" ({torch.cuda.get_device_name(0)})" if torch.cuda.is_available() else " (use Colab for GPU training)"))
except ImportError:
    pass
if sys.version_info < (3, 10):
    lines.append("WARNING: Python 3.10+ required")
print("\n".join(lines))
Path("documentation").mkdir(exist_ok=True)
Path("documentation/environment_report.txt").write_text("\n".join(lines))
print("\nEnvironment check complete.")
