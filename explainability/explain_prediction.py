"""Grad-CAM explainability utilities."""

import torch
import numpy as np
from PIL import Image


def explain_image(model, cfg, image, device):
    target_layer = getattr(model, "gradcam_layer", None)

    if target_layer is None:
        raise ValueError("Model does not expose gradcam_layer.")

    activations = []
    gradients = []

    def forward_hook(module, inputs, output):
        activations.append(output)

    def backward_hook(module, grad_input, grad_output):
        gradients.append(grad_output[0])

    forward_handle = target_layer.register_forward_hook(forward_hook)
    backward_handle = target_layer.register_full_backward_hook(backward_hook)

    try:
        from ml_model.image_preprocessing import build_transform

        transform = build_transform(
            False,
            cfg.get("img_size", 224),
            cfg.get("resize_mode", "resize"),
        )

        model.eval()
        model.zero_grad(set_to_none=True)

        input_tensor = transform(image).unsqueeze(0).to(device)
        output = model(input_tensor)

        probabilities = torch.softmax(output, dim=1)
        class_index = int(probabilities[0].argmax().item())

        output[0, class_index].backward()

        if not activations or not gradients:
            raise RuntimeError("Grad-CAM hooks did not capture features.")

        weights = gradients[0].mean(dim=(2, 3), keepdim=True)
        cam = torch.relu((weights * activations[0]).sum(dim=1, keepdim=True))

        cam = torch.nn.functional.interpolate(
            cam,
            size=(image.height, image.width),
            mode="bilinear",
            align_corners=False,
        )[0, 0].detach().cpu().numpy()

        cam -= cam.min()
        if cam.max() > 0:
            cam /= cam.max()

        heatmap = Image.fromarray(
            np.uint8(cam * 255)
        ).convert("RGB")

        overlay = Image.blend(
            image.convert("RGB").resize(heatmap.size),
            heatmap,
            alpha=0.4,
        )

        return {
            "prob_ai": float(probabilities[0, 1].detach().item()),
            "overlay": overlay,
        }

    finally:
        forward_handle.remove()
        backward_handle.remove()
