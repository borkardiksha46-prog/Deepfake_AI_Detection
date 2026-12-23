import io
from fastapi.testclient import TestClient
from PIL import Image
from fastapi_service import config
from fastapi_service.main import app


def test_missing_model_returns_503_not_fake_prediction(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PATH", tmp_path / "missing.pth")
    with TestClient(app) as c:
        assert c.get("/health").json()["status"] == "degraded"
        b = io.BytesIO(); Image.new("RGB", (64, 64)).save(b, "PNG")
        r = c.post("/predict", files={"file": ("a.png", b.getvalue(), "image/png")})
        assert r.status_code == 503 and r.json()["error"]["code"] == "MODEL_UNAVAILABLE"
        assert "Traceback" not in r.text


def test_corrupt_checkpoint_does_not_crash_app(tmp_path, monkeypatch):
    bad = tmp_path / "bad.pth"; bad.write_bytes(b"corrupt")
    monkeypatch.setattr(config, "MODEL_PATH", bad)
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
