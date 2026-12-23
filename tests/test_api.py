import io
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if __name__ == "__main__":
    import subprocess

    raise SystemExit(subprocess.call([
        sys.executable, "-m", "pytest", "-q", str(Path(__file__).resolve())
    ]))

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from fastapi_service import config, history_store
from fastapi_service.main import app


def png_bytes(size=(96, 96)):
    b = io.BytesIO(); Image.effect_noise(size, 40).convert("RGB").save(b, "PNG"); return b.getvalue()


@pytest.fixture
def client(ckpt, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PATH", ckpt)
    monkeypatch.setattr(config, "MODEL_CONFIDENCE_THRESHOLD", 0.0)
    with TestClient(app) as c:
        yield c


def test_health_ok(client):
    r = client.get("/health").json()
    assert r["model_loaded"] and r["status"] == "ok"
    assert r["model_mode"] == "production"
    assert r["max_upload_mb"] == config.MAX_UPLOAD_MB
    assert r["model_info"]["spatial_branch"] == "ResNet-18"
    assert r["model_info"]["frequency_branch"] == "FFT FrequencyEncoder"


def test_model_status_returns_loaded_model_metadata(client):
    response = client.get("/model/status")
    assert response.status_code == 200
    body = response.json()
    assert body["ready"] and body["status"] == "ready"
    assert body["model"]["name"] == "fusion"


def test_health_explains_missing_model_checkpoint(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MODEL_PATH", tmp_path / "missing.pth")
    with TestClient(app) as c:
        response = c.get("/health")
        status_response = c.get("/model/status")
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "degraded" and not body["model_loaded"]
    assert "No trained model checkpoint found" in body["detail"]
    assert status_response.status_code == 200
    assert status_response.json()["ready"] is False
    assert status_response.json()["message"] == (
        "AI detection model is not available. Please configure and load a trained model."
    )


def test_predict_with_explanation(client):
    r = client.post("/predict", files={"file": ("x.png", png_bytes(), "image/png")})
    assert r.status_code == 200
    j = r.json()
    assert j["label"] in ("real", "ai_generated") and abs(j["probability_ai"] + j["probability_real"] - 1) < 1e-3
    assert j["verdict_available"] and j["analysis_status"] == "completed"
    assert j["explanation"]["heatmap_png_base64"]


def test_predict_without_explanation(client):
    j = client.post("/predict?explain=false", files={"file": ("x.png", png_bytes(), "image/png")}).json()
    assert j["explanation"] is None


def test_predict_marks_below_threshold_as_inconclusive(client, monkeypatch):
    def low_confidence_prediction(_image, explain=False):
        return {
            "model_mode": "production",
            "analysis_status": "completed",
            "verdict_available": True,
            "label": "ai_generated",
            "prediction": 1,
            "confidence": 0.55,
            "confidence_level": "low",
            "probability_ai": 0.55,
            "probability_real": 0.45,
            "model_name": "resnet",
            "model_info": {"version": "1.0", "architecture": "resnet50"},
            "inference_ms": 10.0,
            "model_notice": None,
            "explanation": None,
        }

    monkeypatch.setattr(config, "MODEL_CONFIDENCE_THRESHOLD", 0.65)
    monkeypatch.setattr("fastapi_service.main.service.predict", low_confidence_prediction)
    response = client.post(
        "/predict?explain=false",
        files={"file": ("low-confidence.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["analysis_status"] == "inconclusive"
    assert body["label"] == "inconclusive"
    assert body["prediction"] is None and not body["verdict_available"]
    assert body["confidence"] == 0.55


def test_versioned_analyze_returns_model_and_real_image_signals(client):
    response = client.post(
        "/api/v1/analyze?explain=false",
        files={"file": ("analysis.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] and body["analysis_id"]
    assert body["prediction"]["status"] in ("completed", "inconclusive")
    assert body["model"]["name"] == "fusion"
    assert len(body["analysis"]["frequency_analysis"]["radial_profile"]) == 32
    assert 0 <= body["analysis"]["spatial_analysis"]["edge_density"] <= 1
    assert body["processing_time"] >= 0


def test_versioned_history_filter_pagination_detail_and_statistics(client):
    for filename in ("first.png", "second.png"):
        response = client.post(
            "/predict?explain=false",
            files={"file": (filename, png_bytes(), "image/png")},
        )
        assert response.status_code == 200

    page = client.get("/api/v1/history", params={"limit": 1, "search": "first"})
    assert page.status_code == 200
    body = page.json()
    assert body["total"] == 1 and len(body["items"]) == 1
    record_id = body["items"][0]["id"]
    assert client.get(f"/api/v1/history/{record_id}").json()["file_name"] == "first.png"

    stats = client.get("/api/v1/statistics").json()
    assert stats["total"] == 2
    assert stats["real_count"] + stats["ai_generated_count"] == 2

    assert client.delete(f"/api/v1/history/{record_id}").status_code == 204
    assert client.get(f"/api/v1/history/{record_id}").status_code == 404


def test_inconclusive_history_filter_includes_records_without_a_verdict(client):
    history_store.add(
        config.HISTORY_DB_PATH,
        "uncertain.png",
        {"model_mode": "production", "analysis_status": "inconclusive", "label": "inconclusive", "model_name": "resnet"},
    )
    history_store.add(
        config.HISTORY_DB_PATH,
        "demo.png",
        {"model_mode": "demo", "analysis_status": "no_verdict", "label": None, "model_name": "demo"},
    )

    response = client.get("/api/v1/history", params={"label": "inconclusive"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert {record["file_name"] for record in body["items"]} == {"uncertain.png", "demo.png"}


def test_invalid_inputs_return_structured_errors(client):
    r = client.post("/predict", files={"file": ("x.png", b"junk", "image/png")})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_IMAGE"
    assert client.post("/predict").status_code == 422
    assert client.post("/predict", files={"file": ("x.exe", b"MZ", "application/octet-stream")}).status_code == 415
    assert client.post("/predict", files={"file": ("x.bmp", b"BM", "image/bmp")}).status_code == 415
    assert client.get("/nope").status_code == 404


def test_synthetic_demo_never_returns_a_verdict_or_explanation(synthetic_ckpt, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MODEL_PATH", synthetic_ckpt)
    monkeypatch.setattr(config, "HISTORY_DB_PATH", tmp_path / "demo-history.sqlite3")
    with TestClient(app) as c:
        response = c.post(
            "/predict",
            files={"file": ("demo.png", png_bytes(), "image/png")},
        )
        history = c.get("/history").json()

    assert response.status_code == 200
    result = response.json()
    assert result["model_mode"] == "demo"
    assert result["analysis_status"] == "no_verdict"
    assert result["verdict_available"] is False
    assert result["label"] is None
    assert result["probability_ai"] is None
    assert result["confidence"] is None
    assert result["explanation"] is None
    assert history[0]["result_status"] == "no_verdict"
    assert history[0]["probability_ai"] is None


def test_history_delete_and_clear(client):
    for name in ("first.png", "second.png"):
        response = client.post(
            "/predict",
            files={"file": (name, png_bytes(), "image/png")},
        )
        assert response.status_code == 200

    records = client.get("/history").json()
    assert [record["file_name"] for record in records] == ["second.png", "first.png"]
    assert records[0]["result_status"] == "completed"

    assert client.delete(f"/history/{records[0]['id']}").status_code == 204
    assert len(client.get("/history").json()) == 1
    assert client.delete("/history").status_code == 204
    assert client.get("/history").json() == []


def test_history_persists_across_api_restarts(ckpt, monkeypatch, tmp_path):
    history_path = tmp_path / "persistent-history.sqlite3"
    monkeypatch.setattr(config, "MODEL_PATH", ckpt)
    monkeypatch.setattr(config, "HISTORY_DB_PATH", history_path)
    with TestClient(app) as first_client:
        response = first_client.post(
            "/predict",
            files={"file": ("saved.png", png_bytes(), "image/png")},
        )
        assert response.status_code == 200

    with TestClient(app) as second_client:
        records = second_client.get("/history").json()

    assert len(records) == 1
    assert records[0]["file_name"] == "saved.png"


def test_history_stores_only_sanitized_filename_and_metadata(client):
    response = client.post(
        "/predict",
        files={"file": ("../../private.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 200
    record = client.get("/history").json()[0]
    assert record["file_name"] == "private.png"
    assert "private" not in str(record).replace("private.png", "")
