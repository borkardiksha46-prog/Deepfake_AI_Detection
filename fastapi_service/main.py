"""Run: uvicorn fastapi_service.main:app --port 8002 (Swagger UI: /docs, web UI: /)."""
import logging
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from fastapi_service import config
from fastapi_service.error_handlers import register_handlers
from fastapi_service import history_store
from fastapi_service.image_analysis import extract_image_signals
from fastapi_service.image_validator import validate_image
from fastapi_service.prediction_service import service
from fastapi_service.schemas import (
    ErrorResponse,
    AnalysisResponse,
    HealthResponse,
    HistoryRecord,
    ModelStatusResponse,
    PredictionResponse,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    history_store.initialize(config.HISTORY_DB_PATH)
    service.load()  # the app still starts if the model is missing; /predict then returns 503
    yield


app = FastAPI(title="AI-Generated Image Detection API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])
register_handlers(app)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health():
    if service.available:
        detail = None
    elif not config.MODEL_PATH.is_file():
        detail = "No trained model checkpoint found. Train a model or set MODEL_PATH to an existing checkpoint."
    else:
        detail = "The model checkpoint could not be loaded. Check the server log and verify the checkpoint."
    model_notice = (
        "Synthetic demo model only. It cannot determine whether uploaded images are AI-generated."
        if service.available and (service.cfg or {}).get("synthetic_demo")
        else None
    )
    return HealthResponse(
        status="ok" if service.available else "degraded",
        model_loaded=service.available,
        model_mode=service.model_mode,
        model_name=(service.cfg or {}).get("name"),
        model_info=service.model_info,
        model_notice=model_notice,
        device=str(service.device) if service.device else None,
        max_upload_mb=config.MAX_UPLOAD_MB,
        detail=detail,
    )


@app.get("/model/status", response_model=ModelStatusResponse, tags=["system"])
def model_status():
    if service.available:
        message = None
    elif not config.MODEL_PATH.is_file():
        message = "AI detection model is not available. Please configure and load a trained model."
    else:
        message = "The configured model could not be loaded. Check the server log."
    return ModelStatusResponse(
        ready=service.available,
        status="ready" if service.available else "unavailable",
        model_mode=service.model_mode,
        model=service.model_info,
        device=str(service.device) if service.device else None,
        message=message,
    )


async def _process_upload(file: UploadFile, explain: bool, use_threshold: bool = False):
    started = time.perf_counter()
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)  # never read more than the limit + 1 byte
    image = validate_image(file.filename, data)
    result = service.predict(image, explain=explain)
    if (
        use_threshold
        and result["model_mode"] == "production"
        and result["confidence"] < config.MODEL_CONFIDENCE_THRESHOLD
    ):
        result["label"] = "inconclusive"
        result["prediction"] = None
        result["analysis_status"] = "inconclusive"
        result["verdict_available"] = False
    result["image_analysis"] = extract_image_signals(image)
    record = history_store.add(config.HISTORY_DB_PATH, file.filename, result)
    result["analysis_timestamp"] = record["created_at"]
    return result, record, time.perf_counter() - started


@app.post("/predict", response_model=PredictionResponse, responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
          415: {"model": ErrorResponse}, 503: {"model": ErrorResponse}}, tags=["detection"])
async def predict(
    file: UploadFile = File(...),
    explain: bool = Query(True, description="Include model-backed Grad-CAM when available"),
):
    result, _, _ = await _process_upload(file, explain, use_threshold=True)
    return result


@app.post("/api/v1/analyze", response_model=AnalysisResponse, tags=["detection"])
async def analyze(
    file: UploadFile = File(...),
    explain: bool = Query(True, description="Include model-backed Grad-CAM when available"),
):
    result, record, processing_time = await _process_upload(file, explain, use_threshold=True)
    label = result["label"]
    return {
        "success": True,
        "analysis_id": str(record["id"]),
        "prediction": {
            "label": label.upper() if label else None,
            "confidence": result["confidence"],
            "status": result["analysis_status"],
        },
        "model": {
            "name": result["model_name"],
            "version": (result.get("model_info") or {}).get("version"),
            "architecture": (result.get("model_info") or {}).get("architecture"),
        },
        "analysis": result["image_analysis"],
        "processing_time": round(processing_time, 4),
        "created_at": record["created_at"],
        "disclaimer": result.get(
            "disclaimer",
            "A model estimate is not proof of authenticity. Results can vary on unfamiliar generators, "
            "compression, resizing, and image editing.",
        ),
    }


@app.get("/history", response_model=list[HistoryRecord], tags=["history"])
def get_history():
    return history_store.list_all(config.HISTORY_DB_PATH)


@app.get("/api/v1/history", tags=["history"])
def get_history_page(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=120),
    label: Literal["real", "ai_generated", "inconclusive"] | None = None,
):
    return {
        "items": history_store.list_all(config.HISTORY_DB_PATH, limit, offset, search, label),
        "total": history_store.count(config.HISTORY_DB_PATH, search, label),
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/v1/history/{record_id}", response_model=HistoryRecord, tags=["history"])
def get_history_record(record_id: int):
    record = history_store.get(config.HISTORY_DB_PATH, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="History record not found.")
    return record


@app.delete("/history/{record_id}", status_code=204, tags=["history"])
def delete_history_record(record_id: int):
    if not history_store.delete(config.HISTORY_DB_PATH, record_id):
        raise HTTPException(status_code=404, detail="History record not found.")
    return Response(status_code=204)


@app.delete("/api/v1/history/{record_id}", status_code=204, tags=["history"])
def delete_history_record_v1(record_id: int):
    if not history_store.delete(config.HISTORY_DB_PATH, record_id):
        raise HTTPException(status_code=404, detail="History record not found.")
    return Response(status_code=204)


@app.delete("/history", status_code=204, tags=["history"])
def clear_history():
    history_store.clear(config.HISTORY_DB_PATH)
    return Response(status_code=204)


@app.get("/api/v1/statistics", tags=["system"])
def get_statistics():
    return history_store.statistics(config.HISTORY_DB_PATH)


@app.get("/.well-known/appspecific/com.chrome.devtools.json", include_in_schema=False)
def chrome_devtools_discovery():
    # Chrome may request this optional discovery file automatically. An empty
    # response keeps the browser's background probe out of the 404 error log.
    return Response(status_code=204)


if config.FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
