# Project Inspection and Implementation Plan

## Current architecture

- **Frontend:** React/Vite dashboard with image upload, preview, model status, analysis report, and history views.
- **Backend:** FastAPI/Uvicorn serves the UI, validates uploads, calls a shared PyTorch prediction service, and exposes health, prediction, and history routes.
- **Persistence:** SQLite stores analysis metadata only; uploaded image bytes are not retained.
- **ML:** PyTorch implementations for CNN, ResNet, frequency, and spatial/frequency fusion models; shared training/evaluation utilities and a GenImage manifest pipeline.
- **Deployment:** Local launcher and Docker/Compose configuration; the optional Spring Boot gateway is not required for the primary inference path.

## Existing working functionality

- Image validation checks supported formats, actual decoded image content, file size, and pixel dimensions.
- Demo mode explicitly does not return an authenticity verdict.
- Prediction history can be listed, searched, filtered, paginated, and deleted.
- The React interface calls the FastAPI service and handles model-unavailable, demo, and inconclusive states.
- The dataset manifest contains 8,000 verified GenImage samples, all with existing paths: 4,800 train, 1,200 validation, and 2,000 test. Each split contains 50% AI-generated and 50% nature images, all from Stable Diffusion V1.4.
- Cached ImageNet ResNet-50 initialization is available. The runtime has CPU-only PyTorch and no CUDA device.
- A five-epoch ResNet-50 classifier-head run has completed on this manifest. The ImageNet-pretrained backbone remained frozen.
- The real checkpoint records dataset/version and held-out test metrics; the application exposes this metadata.

## Validation results

- Held-out test split: n=2,000; accuracy 0.762, precision 0.8032, recall 0.6940, F1 0.7446, ROC-AUC 0.8415.
- Python suite: 50 passed. React production build: passed.
- The real-checkpoint service passed live health/model-status/docs checks and image uploads through `/predict` and `/api/v1/analyze`. A 52.9% confidence sample correctly returned an inconclusive result, including in the workspace UI; Grad-CAM also rendered.
- The browser-rendered UI showed the real model metadata and held-out metrics. The local launcher and `.env.example` now select the trained checkpoint by default; demo mode is an explicit opt-in.

## Remaining gaps and limitations

- The dataset contains only Stable Diffusion V1.4. No unseen-generator, face-deepfake, or robustness metrics are available.
- This run trained only a classification head on frozen ImageNet-pretrained features. It is not a trained frequency/fusion model.
- Near-duplicate leakage has not been checked; prior verification covers exact hashes and label conflicts only.
- Docker and the optional Spring Boot gateway have not been validated.

## Scope and research caveat

The local training environment is CPU-only. Results apply only to the held-out Stable Diffusion V1.4 split; they do not establish deepfake-face or unseen-generator detection.
