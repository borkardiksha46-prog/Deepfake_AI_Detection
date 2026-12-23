import subprocess
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fastapi_service import config  # noqa: E402
from ml_model.model_factory import build_model, save_checkpoint  # noqa: E402


@pytest.fixture(autouse=True)
def isolate_history_database(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "HISTORY_DB_PATH", tmp_path / "history.sqlite3")


@pytest.fixture(scope="session")
def synth(tmp_path_factory):
    """Tiny synthetic GenImage-style dataset + manifest in a temp dir (never touches your real data)."""
    d = tmp_path_factory.mktemp("synth")
    raw, man = d / "raw", d / "man"
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=ROOT, check=True, capture_output=True, text=True)
    run("scripts/make_synthetic_genimage.py", "--out", str(raw), "--n_train", "20", "--n_val", "10", "--size", "96")
    run("tests/verify_dataset.py", "--data_root", str(raw), "--generators", "Stable Diffusion V1.4", "ADM", "--output", str(man / "v.csv"))
    run("ml_model/prepare_splits.py", "--input", str(man / "v.csv"), "--output", str(man / "final.csv"))
    return dict(raw=raw, manifest=man / "final.csv", report=man / "v.csv")


@pytest.fixture(scope="session")
def ckpt(tmp_path_factory):
    """Untrained tiny checkpoint - only to test plumbing, not accuracy."""
    p = tmp_path_factory.mktemp("m") / "tiny" / "best.pth"
    cfg = dict(name="fusion", arch="resnet18", pretrained=False, freeze="none", freq_mode="fft", img_size=64, resize_mode="resize")
    torch.manual_seed(0)
    save_checkpoint(p, build_model(**cfg), cfg)
    return p


@pytest.fixture
def synthetic_ckpt(ckpt, tmp_path):
    payload = torch.load(ckpt, map_location="cpu", weights_only=False)
    payload["config"]["synthetic_demo"] = True
    path = tmp_path / "synthetic_demo.pth"
    torch.save(payload, path)
    return path
