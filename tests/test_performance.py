import time
import torch
from ml_model.model_factory import load_checkpoint
from fastapi_service.prediction_service import PredictionService
from fastapi_service import config
from PIL import Image


def test_inference_time_reasonable(ckpt, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PATH", ckpt)
    s = PredictionService(); s.load()
    img = Image.new("RGB", (256, 256), "gray")
    s.predict(img)  # warm-up
    t = time.perf_counter()
    for _ in range(5):
        s.predict(img, explain=False)
    assert (time.perf_counter() - t) / 5 < 2.0   # seconds per image on CPU for the tiny test model
