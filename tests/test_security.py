import io
from fastapi.testclient import TestClient
from PIL import Image
from fastapi_service import config
from fastapi_service.main import app


def img():
    b = io.BytesIO(); Image.new("RGB", (64, 64), "blue").save(b, "PNG"); return b.getvalue()


def test_path_traversal_filename_is_harmless(ckpt, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MODEL_PATH", ckpt)
    with TestClient(app) as c:
        r = c.post("/predict", files={"file": ("../../etc/passwd.png", img(), "image/png")})
        assert r.status_code == 200          # name is only used for its extension; nothing is written to disk
        assert c.post("/predict", files={"file": ("../../x.php", img(), "image/png")}).status_code == 415


def test_oversized_upload_rejected(ckpt, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PATH", ckpt)
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 1000)
    with TestClient(app) as c:
        r = c.post("/predict", files={"file": ("a.png", b"\x89PNG" + b"0" * 5000, "image/png")})
        assert r.status_code == 413


def test_fake_extension_with_non_image_content(ckpt, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PATH", ckpt)
    with TestClient(app) as c:
        assert c.post("/predict", files={"file": ("a.jpg", b"<?php system($_GET[0]); ?>", "image/jpeg")}).status_code == 400
