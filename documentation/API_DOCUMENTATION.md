# API (FastAPI) - interactive docs at `/docs`
`GET /health` -> service/model status, `model_mode`, configured model branches, and `max_upload_mb`.
`GET /model/status` -> readiness, model metadata, and a safe unavailable message (no local paths).
When present in the trained checkpoint, `/health` and `/model/status` also expose held-out test metrics and dataset/version metadata.

`POST /predict?explain=true|false` (multipart field `file`; JPG/JPEG/PNG/WEBP, <=10 MB, >=32 px)
returns the classifier response and computed `image_analysis` summaries. The spatial and FFT values are descriptive
image measurements, not separate authenticity predictions.

`POST /api/v1/analyze?explain=true|false` provides a versioned analysis wrapper:
```json
{
  "success": true,
  "analysis_id": "1",
  "prediction": {"label": "REAL", "confidence": 0.81, "status": "completed"},
  "model": {"name": "resnet", "version": "1.0", "architecture": "resnet50"},
  "analysis": {
    "spatial_analysis": {"width": 512, "height": 512, "edge_density": 0.2},
    "frequency_analysis": {"method": "FFT", "high_frequency_energy_ratio": 0.12, "radial_profile": []}
  },
  "processing_time": 0.42,
  "created_at": "<server-generated UTC timestamp>"
}
```
The values are generated at request time. If the classifier's top-class confidence is below
`MODEL_CONFIDENCE_THRESHOLD` (default `0.65`), both `/predict` and the versioned endpoint return an inconclusive
status and no verdict; the threshold is a decision rule, not a calibrated probability guarantee.

`GET /api/v1/history?limit=50&offset=0&search=...&label=...` returns paginated metadata and a total count.
`GET /api/v1/history/{id}` retrieves one record. `DELETE /api/v1/history/{id}` removes one record.
`GET /api/v1/statistics` returns actual SQLite counts.

The legacy prediction response shape is:
```json
{"model_mode":"demo","analysis_status":"no_verdict","verdict_available":false,
 "label":null,"prediction":null,"confidence":null,"probability_ai":null,"probability_real":null,
 "model_name":"fusion","model_info":{"architecture":"resnet18","spatial_branch":"ResNet-18",
 "frequency_branch":"FFT FrequencyEncoder"},"inference_ms":null,
 "analysis_timestamp":"<server-generated UTC timestamp>","explanation":null,
 "disclaimer":"Demo mode does not produce an authenticity verdict or model-backed explanation."}
```
The example shows the current synthetic demo checkpoint. For a non-demo trained checkpoint, the response includes `analysis_status: "completed"`, `verdict_available: true`, and the classifier's actual label, confidence, and probabilities. Explanation is optional and is present only when the loaded model supports it.

`GET /history` returns metadata-only saved analyses. `DELETE /history/{id}` removes one record and `DELETE /history` clears all records. Uploaded image bytes are not persisted.

Errors always: `{"error":{"code":"...","message":"..."}}`

| HTTP | code | cause |
|---|---|---|
| 400 | EMPTY_FILE / INVALID_IMAGE / IMAGE_TOO_SMALL | bad upload |
| 413 | FILE_TOO_LARGE | over `MAX_UPLOAD_MB` |
| 415 | UNSUPPORTED_TYPE | extension/format not allowed |
| 422 | BAD_REQUEST | missing `file` field |
| 503 | MODEL_UNAVAILABLE | checkpoint missing/corrupt - **no fake prediction is ever returned** |
| 500 | INFERENCE_FAILED / INTERNAL_ERROR | details only in `logs`/server log |

Env: `MODEL_PATH`, `DEVICE`, `MAX_UPLOAD_MB`, `MODEL_CONFIDENCE_THRESHOLD`, `CORS_ORIGINS`, `HISTORY_DB_PATH`.
Security: uploads are processed in memory only; client file names are never used as paths; pixel-count limit blocks decompression bombs.
