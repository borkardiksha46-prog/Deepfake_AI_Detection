"""Image preprocessing and distortion utilities."""

import io

import numpy as np
import torch
from PIL import Image, ImageFilter
from torchvision import transforms

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def build_transform(training=False, img_size=224, resize_mode="resize"):
    """Build image transformations for model training or inference."""
    if img_size <= 0:
        raise ValueError("img_size must be positive.")

    if resize_mode not in ("resize", "center_crop"):
        raise ValueError(f"Unsupported resize_mode: {resize_mode}")

    operations = []

    if resize_mode == "resize":
        operations.append(transforms.Resize((img_size, img_size)))
    else:
        operations.extend([
            transforms.Resize(img_size),
            transforms.CenterCrop(img_size),
        ])

    if training:
        operations.append(transforms.RandomHorizontalFlip(p=0.5))

    operations.extend([
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    return transforms.Compose(operations)


def denormalize(tensor):
    """Convert a normalized image tensor into an RGB NumPy array."""
    if not isinstance(tensor, torch.Tensor):
        raise TypeError("Expected a PyTorch tensor.")

    if tensor.ndim != 3 or tensor.shape[0] != 3:
        raise ValueError("Expected tensor shape (3, H, W).")

    mean = torch.tensor(IMAGENET_MEAN, device=tensor.device).view(3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=tensor.device).view(3, 1, 1)

    image = tensor.detach() * std + mean
    image = image.clamp(0, 1).permute(1, 2, 0).cpu().numpy()

    return image


def apply_distortion(image, kind, level):
    """Apply an image distortion while preserving original dimensions."""
    if not isinstance(image, Image.Image):
        raise TypeError("Expected a PIL Image.")

    original_size = image.size
    image = image.convert("RGB")

    if kind == "jpeg":
        quality = max(1, min(100, int(level)))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=quality)
        buffer.seek(0)
        result = Image.open(buffer).convert("RGB").copy()

    elif kind == "resize":
        scale = float(level)
        if not 0 < scale <= 1:
            raise ValueError("Resize level must be greater than 0 and at most 1.")

        small_size = (
            max(1, int(image.width * scale)),
            max(1, int(image.height * scale)),
        )
        result = image.resize(small_size, Image.Resampling.BILINEAR)
        result = result.resize(original_size, Image.Resampling.BILINEAR)

    elif kind == "blur":
        result = image.filter(ImageFilter.GaussianBlur(radius=float(level)))

    elif kind == "noise":
        amount = float(level)
        if amount < 0:
            raise ValueError("Noise level cannot be negative.")

        array = np.asarray(image).astype(np.float32)
        noise = np.random.normal(0, amount, array.shape)
        array = np.clip(array + noise, 0, 255).astype(np.uint8)
        result = Image.fromarray(array, mode="RGB")

    else:
        raise ValueError(f"Unsupported distortion: {kind}")

    if result.size != original_size:
        result = result.resize(original_size)

    return result
