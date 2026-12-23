import pytest
import torch
from ml_model.image_preprocessing import apply_distortion
from ml_model.model_factory import build_model, load_checkpoint
from explainability.gradcam import GradCAM


@pytest.mark.parametrize("name,kw", [("baseline", {}), ("resnet", {}), ("frequency", {"freq_mode": "fft"}), ("frequency", {"freq_mode": "dct"}),
                                      ("fusion", {"freq_mode": "fft"})])
def test_output_shape_and_gradcam(name, kw):
    m = build_model(name, arch="resnet18", pretrained=False, img_size=64, **kw).eval()
    x = torch.randn(2, 3, 64, 64)
    out = m(x)
    assert out.shape == (2, 2) and torch.isfinite(out).all()
    cam, probs, _ = GradCAM(m)(x[:1])
    assert cam.shape == (64, 64) and 0 <= cam.min() and cam.max() <= 1 and abs(probs.sum() - 1) < 1e-4


def test_unknown_model_raises():
    with pytest.raises(ValueError):
        build_model("nope")


def test_checkpoint_roundtrip_and_errors(ckpt, tmp_path):
    model, cfg = load_checkpoint(ckpt)
    assert cfg["name"] == "fusion"
    with pytest.raises(FileNotFoundError):
        load_checkpoint(tmp_path / "missing.pth")
    bad = tmp_path / "bad.pth"; torch.save({"x": 1}, bad)
    with pytest.raises(ValueError):
        load_checkpoint(bad)


@pytest.mark.parametrize("kind,lvl", [("jpeg", 30), ("resize", 0.5), ("blur", 2), ("noise", 10)])
def test_distortions_keep_size(kind, lvl):
    from PIL import Image
    im = Image.new("RGB", (80, 60), (120, 80, 200))
    assert apply_distortion(im, kind, lvl).size == (80, 60)
