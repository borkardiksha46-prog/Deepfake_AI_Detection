"""Loads the model once and serves predictions. Never fabricates a prediction when the model is unavailable."""
import base64
import io
import logging
import threading
import time

import torch

from explainability.explain_prediction import explain_image
from fastapi_service import config
from fastapi_service.error_handlers import InferenceError, ModelUnavailableError
from ml_model.image_preprocessing import build_transform
from ml_model.model_factory import load_checkpoint
from ml_model.utils import get_device

log = logging.getLogger("api")


class PredictionService:
    def __init__(self):
        self.model = self.cfg = self.device = None
        self.error = None
        self._lock = threading.Lock()

    def load(self):
        try:
            self.device = get_device(config.DEVICE)
            self.model, self.cfg = load_checkpoint(config.MODEL_PATH, self.device)
            self.error = None
            log.info("Model loaded: %s on %s", self.cfg.get("name"), self.device)
        except Exception as e:
            self.model, self.error = None, f"{type(e).__name__}: {e}"
            log.error("Model could not be loaded: %s", self.error)

    @property
    def available(self):
        return self.model is not None

    @property
    def model_mode(self):
        if not self.available:
            return None
        return "demo" if self.cfg.get("synthetic_demo") else "production"

    @property
    def model_info(self):
        if not self.available:
            return None
        cfg = self.cfg
        name = cfg.get("name")
        arch = cfg.get("arch")
        uses_spatial = name in ("resnet", "fusion")
        uses_frequency = name in ("frequency", "fusion")
        spatial_arch = str(arch).removeprefix("resnet") if arch else None
        return {
            "name": name,
            "version": cfg.get("version"),
            "architecture": arch,
            "spatial_branch": f"ResNet-{spatial_arch}" if uses_spatial and spatial_arch else None,
            "frequency_branch": (
                f"{str(cfg.get('freq_mode', 'fft')).upper()} FrequencyEncoder"
                if uses_frequency
                else None
            ),
            "fusion_method": (
                "Projected spatial and frequency features concatenated into an MLP classifier"
                if name == "fusion"
                else None
            ),
            "image_size": cfg.get("img_size"),
            "resize_mode": cfg.get("resize_mode"),
            "training_dataset": cfg.get("dataset_name"),
            "evaluation_metrics": cfg.get("evaluation_metrics"),
        }

    def predict(self, image, explain=False):
        if not self.available:
            raise ModelUnavailableError(
                "No trained model checkpoint is available. Train a model or set MODEL_PATH to an existing checkpoint."
            )
        if self.cfg.get("synthetic_demo"):
            return {
                "model_mode": "demo",
                "analysis_status": "no_verdict",
                "verdict_available": False,
                "label": None,
                "prediction": None,
                "confidence": None,
                "confidence_level": None,
                "probability_ai": None,
                "probability_real": None,
                "model_name": self.cfg.get("name", "unknown"),
                "model_info": self.model_info,
                "inference_ms": None,
                "model_notice": (
                    "Synthetic demo model only. It cannot determine whether uploaded images are AI-generated."
                ),
                "explanation": None,
                "disclaimer": (
                    "Demo mode does not produce an authenticity verdict or model-backed explanation."
                ),
            }
        try:
            t0 = time.perf_counter()
            with self._lock:
                explanation = None
                if explain and hasattr(self.model, "gradcam_layer"):
                    r = explain_image(self.model, self.cfg, image, self.device)
                    p_ai = r["prob_ai"]
                    buf = io.BytesIO(); r["overlay"].save(buf, format="PNG")
                    heat = base64.b64encode(buf.getvalue()).decode()
                    explanation = {"heatmap_png_base64": heat}
                else:
                    tf = build_transform(False, self.cfg.get("img_size", 224), self.cfg.get("resize_mode", "resize"))
                    with torch.no_grad():
                        probabilities = torch.softmax(
                            self.model(tf(image).unsqueeze(0).to(self.device)), 1
                        )[0]
                        if not torch.isfinite(probabilities).all():
                            raise FloatingPointError("Model produced a non-finite probability.")
                        p_ai = float(probabilities[1])
            if not 0 <= p_ai <= 1:
                raise FloatingPointError("NaN probability")
        except Exception as e:
            log.exception("Inference failed")
            raise InferenceError("Prediction failed. The image could not be processed by the model.") from e
        pred = int(p_ai >= 0.5)
        conf = p_ai if pred else 1 - p_ai
        return {
            "model_mode": "production",
            "analysis_status": "completed",
            "verdict_available": True,
            "label": "ai_generated" if pred else "real",
            "prediction": pred,
            "confidence": round(conf, 4),
            "confidence_level": "high" if conf >= 0.85 else "medium" if conf >= 0.65 else "low",
            "probability_ai": round(p_ai, 4),
            "probability_real": round(1 - p_ai, 4),
            "model_name": self.cfg.get("name", "unknown"),
            "model_info": self.model_info,
            "inference_ms": round((time.perf_counter() - t0) * 1000, 1),
            "model_notice": None,
            "explanation": explanation,
        }


service = PredictionService()
