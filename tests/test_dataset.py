import pandas as pd
import torch
from ml_model.genimage_dataset import GenImageDataset


def test_splits_have_no_leakage(synth):
    df = pd.read_csv(synth["manifest"])
    assert set(df.final_split) == {"train", "val", "test", "unseen_test"}
    assert not df.sha256.duplicated().any()
    tr = set(df[df.final_split == "train"].sha256)
    assert not tr & set(df[df.final_split.isin(["val", "test", "unseen_test"])].sha256)
    assert set(df[df.final_split.isin(["train", "val", "test"])].generator) == {"Stable Diffusion V1.4"}
    assert set(df[df.final_split == "unseen_test"].generator) == {"ADM"}


def test_dataset_returns_valid_tensors(synth):
    ds = GenImageDataset(synth["manifest"], "train", synth["raw"])
    x, y = ds[0]
    assert x.shape == (3, 224, 224) and torch.isfinite(x).all() and y in (0, 1)


def test_empty_split_raises(synth):
    import pytest
    with pytest.raises(ValueError):
        GenImageDataset(synth["manifest"], "nonexistent", synth["raw"])


def test_missing_manifest_raises(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        GenImageDataset(tmp_path / "x.csv", "train")


def test_corrupt_and_duplicate_detection(tmp_path, synth):
    import shutil, subprocess, sys
    from pathlib import Path
    raw = tmp_path / "raw"
    shutil.copytree(synth["raw"] / "ADM", raw / "ADM")
    d = raw / "ADM" / "train" / "ai"
    (d / "broken.png").write_bytes(b"not an image")
    shutil.copy(next(d.glob("ADM_train_ai_0000.png")) if list(d.glob("ADM_train_ai_0000.png")) else next(d.glob("A*.png")), d / "dup.png")
    out = tmp_path / "r.csv"
    subprocess.run([sys.executable, "tests/verify_dataset.py", "--data_root", str(raw), "--output", str(out)], check=True, capture_output=True,
                   cwd=Path(__file__).resolve().parents[1])
    df = pd.read_csv(out)
    assert not df[df.path.str.endswith("broken.png")].valid.item()
    assert df.duplicate.sum() == 1
