"""End-to-end: train (2 tiny epochs) -> evaluate -> API-ready checkpoint, on synthetic data."""
import subprocess, sys
from pathlib import Path
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]


def test_train_then_cross_generator(synth, tmp_path):
    py = [sys.executable, "-m"]
    common = ["--manifest", str(synth["manifest"]), "--data_root", str(synth["raw"]), "--num_workers", "0", "--device", "cpu"]
    r = subprocess.run(py + ["training.train_fusion", "--epochs", "1", "--batch_size", "16", "--arch", "resnet18", "--no_pretrained",
                             "--img_size", "64", "--tag", "it_fusion", "--dataset_name", "Synthetic fixture",
                             "--model_version", "test-version"] + common, cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    ck = ROOT / "models" / "it_fusion" / "best.pth"
    assert ck.is_file()
    checkpoint = torch.load(ck, map_location="cpu", weights_only=False)
    assert checkpoint["config"]["dataset_name"] == "Synthetic fixture"
    assert checkpoint["config"]["version"] == "test-version"
    assert set(checkpoint["config"]["evaluation_metrics"]) >= {"accuracy", "precision", "recall", "f1", "roc_auc"}
    r = subprocess.run(py + ["evaluation.cross_generator_test", "--checkpoints", str(ck)] + common, cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    df = pd.read_csv(ROOT / "results" / "generalization_results.csv")
    assert set(df.generator) >= {"ADM", "Stable Diffusion V1.4"}
    import shutil
    shutil.rmtree(ROOT / "models" / "it_fusion"); 
    for f in ROOT.glob("results/it_fusion*"): f.unlink()
