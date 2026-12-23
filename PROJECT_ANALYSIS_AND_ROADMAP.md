# AuthentiQ Project Analysis and Roadmap

**Inspection scope:** current files under `/home/ptspl05/Downloads/Deepfake_AI_Detection`, including React/Vite source, FastAPI source, model/config artifacts, data manifests, tests, scripts, and documentation. No source, configuration, model, or database files were changed for this analysis. Findings below describe the tree inspected on 2026-12-22.

## 1. Project Overview

AuthentiQ is a local image analysis application. Its active web UI is React with Vite, and its active service is FastAPI. The service validates uploaded images, runs a binary ResNet classifier, computes descriptive spatial/FFT measurements, returns a result, and saves analysis metadata in SQLite. It can optionally generate a Grad-CAM overlay when requested and supported.

The configured production checkpoint exists at `models/genimage_resnet50_real/best.pth`. Its metadata describes a ResNet-50 trained on GenImage Stable Diffusion V1.4 data. The code in `ml_model/model_factory.py` currently supports only the `resnet` model name. FFT measurements are descriptive output; they are not currently a classifier branch in the active checkpoint.

There is no login or account system. Navigation is client-side page state in the React app. The UI has Dashboard, Image Authenticity Check, History, and About pages.

## 2. Folder Structure

```text
.
├── data/                      SQLite history DB and older H2-looking artifacts
├── dataset/
│   ├── manifests/              verification and split CSV files
│   ├── processed/              synthetic demo image subset
│   └── raw/                    GenImage and synthetic directory trees
├── documentation/              planning, API, progress, dataset, environment notes
├── explainability/             Grad-CAM inference helper
├── fastapi_service/            FastAPI routes, validation, inference integration, SQLite
├── frontend/
│   ├── public/                 favicon
│   ├── src/                    React app, pages, components, API client, CSS, JS tests
│   └── dist/                   built static frontend served by FastAPI
├── ml_model/                   ResNet model factory, transforms, FFT utilities, device helper
├── models/                     checkpoints and model metadata
├── results/                    evaluation CSVs and plots
├── scripts/                    launch and dataset helper scripts
├── tests/                      Python tests and data inspection utilities
├── Dockerfile, docker-compose.yml
├── requirements.txt, pytest.ini
├── start.sh, start-frontend.sh
└── README.md
```

`frontend/node_modules/`, `.venv/`, Python `__pycache__/`, and other generated/runtime files are present but omitted above. The dataset contains deeper image directories, so this tree summarizes rather than enumerates every image. The inspected `.git/` directory is empty; no Git history or tracked/untracked status could be verified.

## 3. Important File Explanations

| File or folder | Role and evidence |
|---|---|
| `frontend/src/main.jsx` | React entry point; imports `App.jsx` and `styles.css`. |
| `frontend/src/App.jsx` | Holds page selection, service health, statistics, recent history, theme, and navigation state. |
| `frontend/src/pages/DashboardPage.jsx` | Dashboard statistics, activity, model summary and chart. |
| `frontend/src/pages/WorkspacePage.jsx` | Image selection, previews, upload progress, prediction result and analysis cards. |
| `frontend/src/pages/HistoryPage.jsx` | Paginated/filterable records, detail selection, export, delete and clear actions. |
| `frontend/src/pages/AboutPage.jsx` | Project explanation and loaded model metadata/metrics. |
| `frontend/src/pages/historyResult.js` | Shared mapping of backend statuses to the three UI categories. |
| `frontend/src/components/StatCard.jsx`, `Icon.jsx` | Shared statistic card and icon rendering. |
| `frontend/src/services/api.js` | Fetch/XHR client, response validation, timeouts and user-facing API errors. |
| `frontend/src/styles.css` | Shared light/dark theme, responsive page/card styles and component CSS. |
| `frontend/vite.config.js` | Vite development server and API proxy. |
| `fastapi_service/main.py` | FastAPI startup lifecycle and endpoint definitions. |
| `fastapi_service/prediction_service.py` | Loads the checkpoint once and runs classification/Grad-CAM. |
| `fastapi_service/image_validator.py` | In-memory upload validation, format, dimensions, size and pixel limits. |
| `fastapi_service/image_analysis.py` | Computes descriptive RGB, edge and FFT values. |
| `fastapi_service/history_store.py` | SQLite schema and record/statistic operations. |
| `fastapi_service/schemas.py`, `error_handlers.py` | Response models and consistent API error JSON. |
| `fastapi_service/config.py` | Model path, DB path, upload, threshold, CORS and frontend static directory settings. |
| `ml_model/model_factory.py` | ResNet-18/34/50 construction and strict checkpoint loading. Only `name="resnet"` is supported here. |
| `ml_model/image_preprocessing.py` | Resize/crop, ImageNet normalization and distortion helpers. |
| `ml_model/fft_analysis.py` | Grayscale FFT magnitude and radial profile helpers. |
| `explainability/explain_prediction.py` | Grad-CAM helper imported by the inference service. |
| `models/genimage_resnet50_real/` | Active ResNet-50 checkpoint, config, training log and plot. |
| `data/verity_history.sqlite3` | Current FastAPI SQLite database file. |
| `tests/` | Python tests and diagnostic scripts; several test imports refer to absent modules (see below). |
| `documentation/`, `README.md` | Project narrative and instructions; some references are stale relative to the inspected source tree. |

## 4. Used vs Not Currently Used Files

“Used” here means a source reference exists from the active runtime, or a file is a runtime entry/configuration artifact. Lack of a reference is not proof that a file was deleted or never used.

| Classification | Files/components | Notes |
|---|---|---|
| Currently used / required for dev UI | `frontend/src/main.jsx`, `App.jsx`, the four page modules, `Icon.jsx`, `StatCard.jsx`, `historyResult.js`, `services/api.js`, `styles.css`, `frontend/package.json`, `vite.config.js` | Imported directly or selected by `App.jsx`; `HistorySummaryChart.jsx` is a lazy import from Dashboard. |
| Currently used / required for API | `fastapi_service/main.py`, `config.py`, `prediction_service.py`, `history_store.py`, `image_validator.py`, `image_analysis.py`, `schemas.py`, `error_handlers.py`, `ml_model/model_factory.py`, `image_preprocessing.py`, `utils.py`, `explainability/explain_prediction.py` | Imported by FastAPI/model inference. |
| Required for current production inference | `models/genimage_resnet50_real/best.pth` and its compatible config | Present at the configured default location. Startup log observed in the preceding integration check said the `resnet` model loaded on CPU. A full prediction request/browser workflow was not verified. |
| Required when serving built UI | `frontend/dist/` | `config.FRONTEND_DIR` points here and `main.py` mounts it if present. It exists. |
| Used only when explicitly run | `scripts/run_app.sh`, `start.sh`, `start-frontend.sh`, dataset helper scripts, `tests/*`, Python/JS test modules | Not part of each API request, but are launch, development, testing or data tools. `scripts/run_pipeline.sh` currently names missing modules. |
| Not currently used by active UI/API (verified by imports/routes) | `results/*`, `documentation/*`, `models/*/config.json` other than metadata read from the active checkpoint | Results/config artifacts can still serve research/documentation purposes. No active React code calls the versioned `/api/v1/analyze` or individual history-detail route. |
| Duplicate/stray candidate | Root file named `chmod +x start-frontend.sh` and `start-frontend.sh` | The oddly named root file contains the same launcher text as `start-frontend.sh`; no code references the oddly named file. It was not changed. |
| Legacy/overlapping database artifacts | `data/history.mv.db`, `data/history.trace.db` | The active FastAPI code opens `data/verity_history.sqlite3`; no current source references the H2-looking files. The README mentions an optional Spring Boot/H2 gateway, but that folder is absent. |

## 5. Missing and Potentially Deleted Files

### Verified missing references

The following paths are referenced by current tests, scripts or documentation but were not found in the inspected tree:

| Missing path/module | Evidence |
|---|---|
| `ml_model/genimage_dataset.py` | Imported by `tests/test_dataset.py` and `tests/preview_preprocessing.py`. |
| `ml_model/prepare_splits.py` | Called by `tests/conftest.py`, `README.md`, and `scripts/run_pipeline.sh`. |
| `training/` and `training.train_*` modules | Referenced by README and `scripts/run_pipeline.sh`; tests import `training.train_imagefolder` and run `training.train_fusion`. No `training/` directory is present. |
| `evaluation/` and `evaluation.*` modules | Referenced by `scripts/run_pipeline.sh`, README and `tests/test_integration.py`; no `evaluation/` directory is present. |
| `explainability/gradcam.py` | Imported by `tests/test_model.py`; current runtime instead has `explainability/explain_prediction.py`. |
| `notebooks/` and notebook files | Listed in README as workflows; no `notebooks/` directory is present. |
| `springboot_backend/` | Mentioned as an optional gateway by README and Compose; directory is absent, so that Compose profile cannot be verified to start. |
| Model checkpoints under `models/fusion/` and `models/genimage_baseline/` | Those folders contain config metadata but no `best.pth` in the inspected file listing. |

The test suite contains further incompatibilities: `tests/conftest.py` tries to run missing data-preparation modules; `tests/test_model.py` expects `GradCAM` and baseline/frequency/fusion model names, while the current model factory supports only ResNet; the test fixture itself constructs `name="fusion"`. Therefore the README's historical “50 tests passed” note is not evidence that the current tree passes the suite. Backend tests were **Not Verified** as part of this analysis.

### Checkpoints and paths

- The default `MODEL_PATH` resolves to `models/genimage_resnet50_real/best.pth`; the file exists and its JSON config says `name=resnet`, `arch=resnet50`, dataset `GenImage (Stable Diffusion V1.4)`, `synthetic_demo=false`.
- `models/synthetic_demo/best.pth` exists, but its config says `name=fusion`. `load_checkpoint()` calls `build_model(name=...)`, and `build_model()` rejects every name other than `resnet`. Thus this checkpoint is **not loadable by the current factory as written**, despite README instructions describing it as a demo option. This is a code/config mismatch, not a missing checkpoint.
- `models/fusion/best.pth` is absent from the inspected tree, and `models/fusion/config.json` itself describes `name=fusion`, which the factory rejects.
- `config.py` reads environment variables through `os.environ`; it does not load `.env` itself. `start.sh` also does not source `.env`. Values in `.env` only affect launch if exported by the invoking environment or another loader. `.env.example` accurately documents example values, not proof that they are active.

### Git history and deletion claims

The `.git/` directory is empty, and Git commands previously reported that this path is not a Git repository. No commit/object history can be inspected. **Potentially Deleted:** Not Verified. Missing references above do not prove those files existed before or were deleted. No file was restored or recreated.

## 6. Frontend Architecture

`main.jsx` mounts `App.jsx`. `App.jsx` maintains a page key rather than using a URL router. Navigation updates that key; the available screens are Dashboard, Image authenticity check, Detection history, and About. There is no login/authentication component or auth endpoint. The theme is stored in browser `localStorage` under `verity-theme`.

`services/api.js` uses native `fetch` for ordinary JSON calls and `XMLHttpRequest` for upload progress. It does not use Axios. When `VITE_API_BASE_URL` is blank, requests are relative and the Vite proxy forwards them to the configured backend. Response checks reject malformed prediction/statistics/history responses.

The previous UI work in this conversation made `WorkspacePage.jsx` reuse `StatCard` for its four live history metrics and added responsive workspace CSS. A frontend production build and the two existing Node tests completed successfully in the preceding integration turn. This is build/test evidence, not a browser visual check.

## 7. Backend Architecture

FastAPI is created in `fastapi_service/main.py`. Its lifespan initializes SQLite history and calls `service.load()`. A missing or invalid checkpoint leaves the API running in a degraded state; prediction then returns a structured 503 rather than inventing a result. Uvicorn is the ASGI server.

Uploads are read up to `MAX_UPLOAD_BYTES + 1`, checked for extension and actual image format, decoded by Pillow, checked for minimum dimensions and converted to RGB. Image bytes are processed in memory and not saved. Successful attempts save filename and result metadata to SQLite.

The inference path reconstructs the model from checkpoint config using strict state-dict loading. Production classification applies the transform in `ml_model/image_preprocessing.py`, runs a two-class ResNet, and softmaxes its logits. The model chooses AI when `p_ai >= 0.5`; confidence is the chosen class probability. The API then marks production results below `MODEL_CONFIDENCE_THRESHOLD` (default `0.65`) inconclusive. The threshold is a decision rule, not a calibrated correctness guarantee.

The loaded ResNet can produce Grad-CAM with `explain_prediction.py`. FFT and spatial data are separately generated by `image_analysis.py` and returned as descriptive signals; they do not currently influence classifier logits.

## 8. API Documentation

| Endpoint | Method | File path | Purpose | Frontend caller | Response |
|---|---|---|---|---|---|
| `/health` | GET | `fastapi_service/main.py` | Server/model status and metadata | `getHealth()` on app mount and refresh | `HealthResponse` |
| `/model/status` | GET | `fastapi_service/main.py` | Detailed readiness status | None found in `frontend/src` | `ModelStatusResponse` |
| `/predict?explain=true|false` | POST multipart `file` | `fastapi_service/main.py` | Validate, classify, add descriptive signals, save record | `predictImage()` from Workspace | `PredictionResponse` |
| `/api/v1/analyze?explain=true|false` | POST multipart `file` | `fastapi_service/main.py` | Versioned wrapped analysis response | None found in `frontend/src` | `AnalysisResponse` |
| `/history` | GET | `fastapi_service/main.py` | Legacy full record list | None found in `frontend/src` | `list[HistoryRecord]` |
| `/api/v1/history?limit&offset&search&label` | GET | `fastapi_service/main.py` | Paginated and filtered history | `getHistory()`, `getRecentHistory()` | `{items,total,limit,offset}` |
| `/api/v1/history/{record_id}` | GET | `fastapi_service/main.py` | Fetch one record | None; UI selects from loaded page | `HistoryRecord` |
| `/history/{record_id}` | DELETE | `fastapi_service/main.py` | Delete record | `deleteHistoryRecord()` | 204 empty response |
| `/api/v1/history/{record_id}` | DELETE | `fastapi_service/main.py` | Versioned record delete | None found in `frontend/src` | 204 empty response |
| `/history` | DELETE | `fastapi_service/main.py` | Clear records | `clearHistory()` | 204 empty response |
| `/api/v1/statistics` | GET | `fastapi_service/main.py` | Total and category counts | `getStatistics()` | `total`, `real_count`, `ai_generated_count`, `no_verdict_count` |
| `/.well-known/appspecific/com.chrome.devtools.json` | GET | `fastapi_service/main.py` | Quiet empty Chrome discovery probe | Browser may request automatically | 204 |

Actual calling sequence:

1. React mounts and calls `GET /health`, `GET /api/v1/statistics`, and `GET /api/v1/history?limit=5&offset=0`.
2. On upload, the browser validates filename/size locally, then sends multipart `file` to `/predict` through XHR and reports upload progress.
3. FastAPI validates and decodes the image, invokes the loaded model and signal extraction, saves metadata, then returns JSON.
4. React validates the prediction response and displays it. The successful save callback refreshes Dashboard statistics/recent history.
5. History uses paginated `GET /api/v1/history`; delete and clear use the legacy DELETE paths. These paths exist in both backend and Vite proxy configuration.

`frontend/vite.config.js` proxies `/health`, `/model`, `/predict`, `/history`, `/api`, `/openapi.json`, and `/docs` to `VITE_API_BASE_URL` or `http://127.0.0.1:8002`. `services/api.js` defaults its base URL to empty (same-origin). This arrangement is internally consistent for Vite development and same-origin FastAPI serving. The configured CORS origins include localhost and 127.0.0.1 port 5173. **Live browser/API round-trip:** Not Verified in this analysis; earlier attempts were interrupted/blocked by local-port sandbox restrictions.

## 9. AI/ML Model Architecture

- **Active checkpoint:** `models/genimage_resnet50_real/best.pth`; metadata says ResNet-50, 224-pixel resize, ImageNet normalization, frozen pretrained backbone with trained two-class head, dataset GenImage Stable Diffusion V1.4, version 1.0.
- **Actual class implementation:** `ResNetClassifier` in `ml_model/model_factory.py` accepts ResNet-18/34/50 and replaces `fc` with identity before a dropout/linear binary head. Only the model name `resnet` is constructible in this tree.
- **Preprocessing:** Pillow RGB; torchvision resize or center-crop; tensor conversion and ImageNet mean/std normalization. Active checkpoint says `resize`.
- **Prediction:** two logits → softmax → class-1 AI probability. `p_ai >= .5` means AI-generated; otherwise real. Confidence is the probability of the selected top class. Production API confidence below .65 is marked inconclusive.
- **FFT:** `ml_model/fft_analysis.py` computes centered log FFT magnitude and radial averages. `fastapi_service/image_analysis.py` also computes high-frequency energy ratio, RGB mean, and edge density. These are explicitly described as descriptive, not independent predictions, and are not fed into the current ResNet.
- **Fusion:** Not implemented in the active model factory. The folder/config and documentation refer to fusion, but current model construction raises for `name="fusion"`. Do not describe the deployed ResNet checkpoint as a fusion model.
- **Dataset and measured metrics:** checkpoint config and `results/genimage_resnet50_real_results.csv` report 2,000 held-out samples from the Stable Diffusion V1.4 experiment: accuracy 0.762, precision 0.8032, recall 0.694, F1 0.7446, ROC-AUC 0.841506. This is one-generator evidence, not unseen-generator or face-deepfake performance. Values are artifact metadata/results, not independently re-evaluated here.
- **Missing checkpoint behavior:** unavailable/corrupt model is recorded in health status and prediction returns 503 `MODEL_UNAVAILABLE`. No fake prediction is returned.
- **Explainability:** Grad-CAM hooks the ResNet layer4 and creates an overlay when explain is requested. It indicates influential regions, not proof of authenticity.
- **Training scripts:** Not present in this tree. Training history and checkpoint artifacts exist, but source for the README-described trainer modules is missing.

## 10. Database Architecture

The active database is SQLite at `data/verity_history.sqlite3` by default (`HISTORY_DB_PATH` can override it). `history_store.initialize()` is called in the FastAPI lifespan and creates `detection_history` automatically.

Columns: `id`, `file_name`, `created_at`, `model_mode`, `result_status`, `label`, `confidence`, `probability_ai`, `probability_real`, `model_name`, `model_version`, and `inference_ms`. The backend sanitizes filenames and stores no image bytes. Counts are SQL aggregates: total rows; labels `real`; labels `ai_generated`; and records whose `result_status != 'completed'` for unable-to-determine.

`data/history.mv.db` and `data/history.trace.db` are present but appear to be older H2 artifacts. No active FastAPI source references them. The optional Spring Boot project named by README/Compose is missing, so their current owner/use is **Not Verified**.

## 11. Complete Application Workflow

```mermaid
flowchart LR
  U[User selects image] --> R[React Workspace]
  R -->|XHR multipart /predict| V[Vite proxy or same-origin request]
  V --> F[FastAPI]
  F --> IV[Validate extension, bytes, format and dimensions]
  IV --> P[Resize, normalize and run ResNet]
  P --> C[Real / AI score and confidence]
  IV --> S[Descriptive RGB, edge and FFT signals]
  C --> T{Below configured confidence threshold?}
  T -->|Yes| I[Unable to Determine]
  T -->|No| L[Real Image or AI-Generated Image]
  S --> O[API response]
  I --> O
  L --> O
  O --> H[SQLite metadata history]
  O --> R
  R -->|refresh statistics and recent history| F
```

Beginner explanation: the browser sends an image file to the local API. The API checks that it is a valid, supported image, converts it into the size and numeric format expected by the model, and asks the ResNet classifier for two class probabilities. A threshold can suppress low-confidence verdicts. The API also computes basic image/FFT measurements for display and stores the filename and result metadata. It returns the result to React, which shows the result and refreshes the history counts. The original image is not stored by the backend.

## 12. Development Roadmap

| Phase | Completed work | Remaining work | Relevant files | Expected outcome / basic check |
|---|---|---|---|---|
| 1. Environment and Project Structure | Python env, npm dependencies, launch scripts and Docker files are present. | Reconcile env loading and stale/missing module references; confirm install versions in the chosen deployment environment. | `requirements.txt`, `frontend/package.json`, `start.sh`, `Dockerfile` | Repeatable startup; inspect health endpoint and build result. |
| 2. Frontend | React page shell, navigation, theme, responsive pages and API client exist. | Keep UI styles coherent; verify actual browser at desktop/tablet/mobile sizes. | `frontend/src/App.jsx`, pages, `styles.css` | All four screens render and navigation works at each size. |
| 3. Backend and APIs | FastAPI routes, response schemas, error handling, validation and proxy-compatible paths exist. | Verify all endpoints against a running service; document/remove stale claims only in a separate authorized change. | `fastapi_service/`, `frontend/src/services/api.js`, `vite.config.js` | Health, upload, history, delete and statistics requests return matching shapes. |
| 4. AI/ML Model | ResNet-50 production checkpoint and metadata exist and loaded in a prior startup log. | Restore or remove references to absent training modules in a separately approved implementation task; make demo checkpoint loadable or clearly retire its use. | `ml_model/model_factory.py`, `models/` | Production checkpoint round-trip; explicit demo behavior verified. |
| 5. Image Preprocessing and FFT | Resizing/normalization and descriptive FFT/spatial features are implemented. | Decide whether FFT remains descriptive or is added to a supported trained classifier; do not claim fusion before that is implemented and evaluated. | `ml_model/image_preprocessing.py`, `ml_model/fft_analysis.py`, `fastapi_service/image_analysis.py` | Unit checks confirm preprocessing dimensions and descriptive feature response. |
| 6. Database and History | SQLite initialization, pagination, filtering, delete/clear and aggregate counts exist. | Verify active DB selection and lifecycle without using real user history for test records. | `fastapi_service/history_store.py`, `data/`, `HistoryPage.jsx` | Temporary-DB integration tests cover persist, query, statistics, delete and clear. |
| 7. Dashboard and Results | Four result categories, statistics cards, recent records, prediction details and chart exist. | Browser-check empty, demo, production and inconclusive states. | `DashboardPage.jsx`, `WorkspacePage.jsx`, `HistoryPage.jsx`, `historyResult.js` | Category labels and values agree across dashboard, result and history. |
| 8. Testing and Error Handling | Structured errors and frontend response validation exist; Node tests cover About and result mapping. | Repair test references to missing modules and add frontend API/route coverage; run the Python suite after repair. | `tests/`, `frontend/src/pages/*.test.js`, `error_handlers.py` | Test suite runs from a clean environment and covers validation/model/API failures. |
| 9. Model Evaluation | One-generator held-out metrics are recorded. | Evaluate independent generators and robustness conditions with real evaluation code/data; document class balance and limitations. | `results/`, `models/genimage_resnet50_real/config.json`, `documentation/PROGRESS.md` | Reproducible CSV/plots and honest cross-generator findings. |
| 10. Final M.Tech Documentation and Demonstration | Planning, API, progress, dataset and explainability documents exist. | Align docs with files actually present and prepare a demo that states model limits. | `documentation/`, `README.md` | Viva narrative matches active code and verified experiments. |

## 13. Current Project Status

| Area | Status |
|---|---|
| React pages and responsive UI | Implemented; production build and two Node tests passed in the preceding integration work. Browser visual verification is Not Verified. |
| Frontend/backend route naming | Source paths align with FastAPI and Vite proxy config. Live browser round-trip is Not Verified. |
| Production model checkpoint | Present; config is compatible with the ResNet-only factory. Previous startup log reported it loaded on CPU. Actual image prediction was Not Verified in this analysis. |
| Demo/fusion support | Partially documented but not compatible with active factory because checkpoint configs use unsupported `fusion`. |
| Upload validation and metadata history | Implemented in source; an end-to-end image upload/history round-trip is Not Verified here. |
| FFT and feature fusion | FFT descriptive analysis exists; feature fusion is not implemented in the current active model factory. |
| Python training/evaluation/test stack | Incomplete in current tree: referenced source modules are absent and several present tests import them. |
| SQLite | Current database file and initialization code exist. API creates the table on startup. |
| Git/history | Not Verified; `.git/` is empty. |
| Missing/deleted files | Missing references documented above; prior existence/deletion is Not Verified. |

## 14. Recommended Next Steps

1. Resolve the current runtime/test mismatch first: either restore the missing training/evaluation/test modules from an authoritative source or update the tests/docs to describe the present ResNet-only scope. Do not infer which files were deleted because Git history is unavailable.
2. Fix the fusion/demo checkpoint contract in a separately authorized implementation task: ensure supported model names and checkpoint config agree, or explicitly mark those artifacts unsupported.
3. Run the Python API and upload/history integration suite using a temporary database, then verify the dev server/browser against the local API without adding test records to the user database.
4. Keep the active ResNet metric claims limited to the recorded single-generator held-out set; expand independent generator evaluation before making generalization claims.

## 15. M.Tech Viva Explanation

“AuthentiQ is a web application for exploring whether an image may be real or AI-generated. React provides the upload screen, dashboard, history and model information. FastAPI receives the image and validates it in memory. The active model is a ResNet-50 classifier. It produces probabilities for two classes, and the API uses a confidence threshold to return ‘Unable to Determine’ when confidence is low. The API also calculates descriptive RGB, edge and FFT measurements, but these measurements are not a second classifier or a fusion model in the current implementation. It stores result metadata, not image bytes, in SQLite. The measured checkpoint results are from a held-out split of one GenImage generator; they do not prove performance on unseen generators or face deepfakes.”

## Final Safety and Verification Notes

- During this analysis-only task, I inspected files read-only and did not run tests, install packages, change source/configuration/database/model files, or delete/move/rename project items.
- This report is the only file created by this analysis task. It was not present before the report-writing step.
- No Git history was available, so project-wide claims that no earlier files were ever changed/deleted cannot be made from Git evidence.
- Earlier turns in this conversation had already changed `frontend/src/pages/WorkspacePage.jsx` and `frontend/src/styles.css` and ran a frontend production build that wrote `frontend/dist/`. Those predate this pasted analysis-only task. Therefore, the broader claim “no existing project file has ever been modified” is **not true for the full conversation**; this task itself made no such modifications.
- Browser appearance and full live image-upload/API/history behavior are **Not Verified**. Earlier frontend build and Node-test results do not replace browser or backend integration verification.
