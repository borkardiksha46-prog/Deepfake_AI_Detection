"""Model construction and checkpoint loading."""

import json
from pathlib import Path

import torch
import torch.nn as nn
from torchvision import models


class ResNetClassifier(nn.Module):
    """ResNet classifier compatible with the saved encoder.body checkpoint."""

    def __init__(self, arch="resnet50", pretrained=False, dropout=0.0):
        super().__init__()

        if arch not in ("resnet18", "resnet34", "resnet50"):
            raise ValueError(f"Unsupported ResNet architecture: {arch}")

        constructors = {
            "resnet18": models.resnet18,
            "resnet34": models.resnet34,
            "resnet50": models.resnet50,
        }

        weights = "DEFAULT" if pretrained else None
        body = constructors[arch](weights=weights)

        self.encoder = nn.Module()
        self.encoder.body = body

        feature_count = body.fc.in_features
        self.encoder.body.fc = nn.Identity()

        self.head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(feature_count, 2),
        )


    @property
    def gradcam_layer(self):
        """Return the final ResNet stage without registering it twice."""
        return self.encoder.body.layer4

    def forward(self, x):
        features = self.encoder.body(x)
        return self.head(features)


def build_model(
    name,
    arch="resnet18",
    pretrained=False,
    freeze="none",
    freq_mode="fft",
    img_size=224,
    **kwargs,
):
    """Build a supported classifier.

    The ResNet implementation is the checkpoint-compatible model.
    Other architectures are intentionally not approximated here.
    """
    if name != "resnet":
        raise ValueError(
            f"Model type '{name}' has not yet been restored. "
            "Only the checkpoint-compatible ResNet model is currently supported."
        )

    model = ResNetClassifier(
        arch=arch,
        pretrained=pretrained,
        dropout=kwargs.get("dropout", 0.0),
    )

    if freeze == "head":
        for parameter in model.encoder.parameters():
            parameter.requires_grad = False

    elif freeze not in ("none", None):
        raise ValueError(f"Unsupported freeze setting: {freeze}")

    return model


def save_checkpoint(path, model, config, **metadata):
    """Save model weights and configuration."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "state_dict": model.state_dict(),
        "config": dict(config),
        **metadata,
    }

    torch.save(payload, path)


def load_checkpoint(path, device="cpu"):
    """Load a checkpoint and strictly validate its model weights."""
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {path}")

    try:
        checkpoint = torch.load(
            path,
            map_location=device,
            weights_only=True,
        )
    except Exception as exc:
        raise ValueError(f"Could not read checkpoint: {exc}") from exc

    if not isinstance(checkpoint, dict):
        raise ValueError("Invalid checkpoint format.")

    state_dict = checkpoint.get("state_dict")
    config = checkpoint.get("config")

    if not isinstance(state_dict, dict) or not isinstance(config, dict):
        raise ValueError("Checkpoint must contain state_dict and config.")

    name = config.get("name")
    arch = config.get("arch", "resnet18")

    model = build_model(
        name=name,
        arch=arch,
        pretrained=False,
        freeze="none",
        freq_mode=config.get("freq_mode", "fft"),
        img_size=config.get("img_size", 224),
    )

    try:
        model.load_state_dict(state_dict, strict=True)
    except RuntimeError as exc:
        raise ValueError(
            f"Checkpoint weights do not match the reconstructed model: {exc}"
        ) from exc

    model.to(device)
    model.eval()

    return model, config
