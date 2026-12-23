"""Upload validation. Files are processed IN MEMORY only - nothing user-supplied is written to disk,
and client file names are never used as paths (prevents path traversal)."""
import io
import os

from PIL import Image, UnidentifiedImageError

from fastapi_service import config
from fastapi_service.error_handlers import ValidationError

Image.MAX_IMAGE_PIXELS = config.MAX_PIXELS


def validate_image(filename: str | None, data: bytes) -> Image.Image:
    if not data:
        raise ValidationError("The uploaded file is empty.", "EMPTY_FILE")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ValidationError(f"File too large (limit {config.MAX_UPLOAD_MB:g} MB).", "FILE_TOO_LARGE", 413)
    name = os.path.basename((filename or "").replace("\\", "/"))
    ext = os.path.splitext(name)[1].lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        raise ValidationError(f"Unsupported file type '{ext or 'none'}'. Allowed: {', '.join(sorted(config.ALLOWED_EXTENSIONS))}.",
                              "UNSUPPORTED_TYPE", 415)
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format
            probe.verify()
        if fmt not in config.ALLOWED_FORMATS:
            raise ValidationError(f"Unsupported image format '{fmt}'.", "UNSUPPORTED_TYPE", 415)
        img = Image.open(io.BytesIO(data))
        img.load()
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ValidationError("The file is not a valid or readable image.", "INVALID_IMAGE")
    w, h = img.size
    if min(w, h) < config.MIN_DIMENSION:
        raise ValidationError(f"Image too small (minimum {config.MIN_DIMENSION}px per side).", "IMAGE_TOO_SMALL")
    return img.convert("RGB")
