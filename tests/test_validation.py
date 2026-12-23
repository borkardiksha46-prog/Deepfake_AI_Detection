import io
import pytest
from PIL import Image
from fastapi_service import config
from fastapi_service.error_handlers import ValidationError
from fastapi_service.image_validator import validate_image


def png(size=(64, 64)):
    b = io.BytesIO(); Image.new("RGB", size, "red").save(b, "PNG"); return b.getvalue()


def test_valid_image():
    assert validate_image("a.png", png()).mode == "RGB"


@pytest.mark.parametrize("name,data,code", [
    ("a.png", b"", "EMPTY_FILE"), ("a.txt", png(), "UNSUPPORTED_TYPE"), ("a.png", b"garbage", "INVALID_IMAGE"),
    ("a.png", png((8, 8)), "IMAGE_TOO_SMALL"), (None, png(), "UNSUPPORTED_TYPE")])
def test_rejects(name, data, code):
    with pytest.raises(ValidationError) as e:
        validate_image(name, data)
    assert e.value.code == code


def test_too_large(monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 100)
    with pytest.raises(ValidationError) as e:
        validate_image("a.png", png())
    assert e.value.code == "FILE_TOO_LARGE"
