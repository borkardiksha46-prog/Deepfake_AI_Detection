"""Compute descriptive spatial and FFT image signals for analysis reports."""
import numpy as np
from PIL import Image, ImageFilter

from ml_model.fft_analysis import fft_magnitude, radial_profile, to_gray


def extract_image_signals(image: Image.Image) -> dict:
    width, height = image.size
    sampled = image.convert("RGB").resize((128, 128))
    rgb = np.asarray(sampled, dtype=np.float32) / 255.0
    gray = to_gray(image, size=128)
    edges = np.asarray(sampled.convert("L").filter(ImageFilter.FIND_EDGES))
    edge_density = float(np.mean(edges > 32))

    spectrum = np.fft.fftshift(np.fft.fft2(gray))
    power = np.square(np.abs(spectrum))
    yy, xx = np.ogrid[:128, :128]
    distance = np.hypot(yy - 63.5, xx - 63.5)
    high_frequency = distance >= 32
    total_energy = float(power.sum())
    high_frequency_ratio = float(power[high_frequency].sum() / total_energy) if total_energy else 0.0
    profile = radial_profile(fft_magnitude(gray), bins=32)

    return {
        "spatial_analysis": {
            "width": width,
            "height": height,
            "mean_rgb": [round(float(value), 4) for value in rgb.mean(axis=(0, 1))],
            "edge_density": round(edge_density, 4),
        },
        "frequency_analysis": {
            "method": "FFT",
            "high_frequency_energy_ratio": round(high_frequency_ratio, 4),
            "radial_profile": [round(float(value), 4) for value in profile],
        },
        "note": "Descriptive image signals, not independent authenticity predictions.",
    }
