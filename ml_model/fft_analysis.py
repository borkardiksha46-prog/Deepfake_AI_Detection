"""FFT-based image analysis utilities."""

import numpy as np
from PIL import Image


def to_gray(image: Image.Image, size: int = 128) -> np.ndarray:
    """Convert an image into normalized grayscale."""
    if not isinstance(image, Image.Image):
        raise TypeError("Expected a PIL Image.")

    if size <= 0:
        raise ValueError("Size must be positive.")

    gray = image.convert("L").resize((size, size))
    return np.asarray(gray, dtype=np.float32) / 255.0


def fft_magnitude(gray: np.ndarray) -> np.ndarray:
    """Calculate centered FFT magnitude."""
    gray = np.asarray(gray, dtype=np.float32)

    if gray.ndim != 2:
        raise ValueError("Expected a 2D grayscale image.")

    if not np.isfinite(gray).all():
        raise ValueError("Invalid image values.")

    spectrum = np.fft.fft2(gray)
    shifted = np.fft.fftshift(spectrum)

    return np.log1p(np.abs(shifted))


def radial_profile(
    magnitude: np.ndarray,
    bins: int = 32
) -> np.ndarray:
    """Calculate average FFT magnitude by radial frequency."""

    magnitude = np.asarray(magnitude, dtype=np.float32)

    if magnitude.ndim != 2:
        raise ValueError("Expected a 2D magnitude spectrum.")

    if bins <= 0:
        raise ValueError("Bins must be positive.")

    if not np.isfinite(magnitude).all():
        raise ValueError("Invalid magnitude values.")

    height, width = magnitude.shape

    center_y = (height - 1) / 2.0
    center_x = (width - 1) / 2.0

    yy, xx = np.indices((height, width))

    radius = np.sqrt(
        (yy - center_y) ** 2 +
        (xx - center_x) ** 2
    )

    max_radius = radius.max()

    if max_radius == 0:
        return np.zeros(bins, dtype=np.float32)

    indices = np.minimum(
        (radius / max_radius * bins).astype(int),
        bins - 1
    )

    profile = np.zeros(bins, dtype=np.float32)

    for i in range(bins):
        mask = indices == i

        if np.any(mask):
            profile[i] = magnitude[mask].mean()

    return profile
