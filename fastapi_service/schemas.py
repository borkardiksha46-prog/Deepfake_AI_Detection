from typing import Optional

from pydantic import BaseModel


class Explanation(BaseModel):
    method: str = "Grad-CAM"
    heatmap_png_base64: str
    note: str = "Highlighted regions influenced the model's decision; they are not proof of manipulation."


class ModelInfo(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    architecture: Optional[str] = None
    spatial_branch: Optional[str] = None
    frequency_branch: Optional[str] = None
    fusion_method: Optional[str] = None
    image_size: Optional[int] = None
    resize_mode: Optional[str] = None
    training_dataset: Optional[str] = None
    evaluation_metrics: Optional[dict] = None


class SpatialAnalysis(BaseModel):
    width: int
    height: int
    mean_rgb: list[float]
    edge_density: float


class FrequencyAnalysis(BaseModel):
    method: str
    high_frequency_energy_ratio: float
    radial_profile: list[float]


class ImageSignalAnalysis(BaseModel):
    spatial_analysis: SpatialAnalysis
    frequency_analysis: FrequencyAnalysis
    note: str


class PredictionResponse(BaseModel):
    model_mode: str            # "demo" | "production"
    analysis_status: str       # "no_verdict" | "completed" | "inconclusive"
    verdict_available: bool
    label: Optional[str] = None
    prediction: Optional[int] = None
    confidence: Optional[float] = None
    confidence_level: Optional[str] = None
    probability_ai: Optional[float] = None
    probability_real: Optional[float] = None
    model_name: str
    model_info: Optional[ModelInfo] = None
    inference_ms: Optional[float] = None
    analysis_timestamp: str
    model_notice: Optional[str] = None
    image_analysis: Optional[ImageSignalAnalysis] = None
    explanation: Optional[Explanation] = None
    disclaimer: str = (
        "A model estimate is not proof of authenticity. Results can vary on unfamiliar generators, "
        "compression, resizing, and image editing."
    )


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_mode: Optional[str] = None
    model_name: Optional[str] = None
    model_info: Optional[ModelInfo] = None
    model_notice: Optional[str] = None
    device: Optional[str] = None
    max_upload_mb: float
    detail: Optional[str] = None


class HistoryRecord(BaseModel):
    id: int
    file_name: str
    created_at: str
    model_mode: str
    result_status: str
    label: Optional[str] = None
    confidence: Optional[float] = None
    probability_ai: Optional[float] = None
    probability_real: Optional[float] = None
    model_name: str
    model_version: Optional[str] = None
    inference_ms: Optional[float] = None


class ModelStatusResponse(BaseModel):
    ready: bool
    status: str
    model_mode: Optional[str] = None
    model: Optional[ModelInfo] = None
    device: Optional[str] = None
    message: Optional[str] = None


class AnalysisPrediction(BaseModel):
    label: Optional[str] = None
    confidence: Optional[float] = None
    status: str


class AnalysisModel(BaseModel):
    name: str
    version: Optional[str] = None
    architecture: Optional[str] = None


class AnalysisResponse(BaseModel):
    success: bool
    analysis_id: str
    prediction: AnalysisPrediction
    model: AnalysisModel
    analysis: ImageSignalAnalysis
    processing_time: float
    created_at: str
    disclaimer: str
