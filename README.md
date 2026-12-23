# A Robust and Generalizable Framework for Deepfake / AI-Generated Image Detection
### Using Spatial and Frequency-Domain Feature Fusion - RTMU M.Tech CSE (AI & ML)

Runnable project implementing the 12-phase research workflow: GenImage data pipeline -> CNN/ResNet/FFT-DCT/fusion
models -> cross-generator and robustness evaluation -> Grad-CAM -> FastAPI -> web UI (+ optional Spring Boot gateway)
-> tests. The currently evaluated real-data artifact is the ResNet-50 baseline described below; the other research
experiments remain available but are not claimed as completed.

> **Current model status:** a real-data ResNet-50 classifier head has been trained and evaluated on 2,000 held-out
> GenImage Stable Diffusion V1.4 images: accuracy **76.2%**, precision **80.3%**, recall **69.4%**, F1 **74.5%**,
> ROC-AUC **84.2%**. The ImageNet-pretrained ResNet-50 backbone was frozen; this is a single-generator baseline,
> not evidence of unseen-generator or face-deepfake performance. The separate synthetic checkpoint remains demo-only.

## Folder map
| Folder | Phase | Contents |
|---|---|---|
| `tests/` | 2, 11 | `check_environment.py`, `verify_dataset.py`, `check_distribution.py`, `verify_splits.py`, `preview_preprocessing.py` + pytest suites |
| `ml_model/` | 2-6 | `prepare_splits.py`, `genimage_dataset.py`, `image_preprocessing.py`, `baseline_cnn.py`, `resnet_model.py`, `fft_analysis.py`, `dct_analysis.py`, `frequency_model.py`, `fusion_model.py`, `model_factory.py` |
| `training/` | 3-6 | `train_baseline/resnet/frequency/fusion.py` (shared `trainer.py`) |
| `evaluation/` | 3-7 | `evaluate_*.py`, `compare_models.py`, `cross_generator_test.py`, `robustness_test.py`, `compression_test.py`, `metrics.py` |
| `explainability/` | 8 | `gradcam.py`, `explain_prediction.py` |
| `fastapi_service/` | 9 | `main.py`, `prediction_service.py`, `history_store.py`, `image_validator.py`, `schemas.py`, `error_handlers.py`, `config.py` |
| `frontend/` | 10 | React/Vite workspace, history and model-information pages (served by FastAPI at `/`) |
| `springboot_backend/` | 10 (optional) | Maven project: upload gateway + H2 history (**not compiled/tested here**) |
| `notebooks/` | 2-7 | Colab GPU notebook |
| `documentation/` | 1, 12 | planning docs, dataset info, API docs, progress log |

## 1. Setup (Ubuntu + VS Code)
```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv git unzip libgl1 libglib2.0-0
cd Deepfake_AI_Detection
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt          # for CPU-only torch: pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python tests/check_environment.py
```

## 2. Smoke test with synthetic data (2 minutes, CPU)
This creates generated pattern images only. The resulting checkpoint verifies the training and web-app
plumbing; it is **not a real detector**, and its predictions on real images are meaningless.
```bash
python scripts/make_synthetic_genimage.py --n_train 12 --n_val 6 --size 96
python tests/verify_dataset.py --data_root dataset/raw/genimage_synthetic --generators "Stable Diffusion V1.4" ADM BigGAN Midjourney
python ml_model/prepare_splits.py --input dataset/manifests/verification_report.csv --output dataset/manifests/final_dataset.csv --train_generator "Stable Diffusion V1.4"
python -m tests.verify_splits
python -m training.train_fusion --manifest dataset/manifests/final_dataset.csv --data_root dataset/raw/genimage_synthetic --arch resnet18 --no_pretrained --img_size 64 --epochs 2 --batch_size 4 --device cpu --num_workers 0 --tag synthetic_demo --synthetic_demo
pytest -q
```
To run only the API tests, use `.venv/bin/python tests/test_api.py` or `.venv/bin/python -m pytest -q tests/test_api.py`.
To run the synthetic demo checkpoint, set `MODEL_PATH=models/synthetic_demo/best.pth`. Demo mode never returns a REAL/AI-GENERATED verdict, probability, confidence, or Grad-CAM. It is for verifying upload and application plumbing only.

## 2a. Train on a labeled real/fake image dataset
For a real classifier, use a licensed, labeled dataset with independent train, validation, and test splits.
See `notebooks/Real_Fake_ResNet50_Colab.ipynb` for a Google Colab GPU workflow, or run the trainer locally:
```bash
python -m training.train_imagefolder --data_root /path/to/real_fake_dataset --arch resnet50 --epochs 5 --device auto
```
Expected folders are `train/`, `val/` (or `validation/`), and `test/`; each contains `real/` and `fake/`
folders (the aliases `nature/` and `ai/` are supported). The trainer saves an API-compatible
`models/resnet_real_fake/best.pth` checkpoint and held-out metrics in `results/resnet_real_fake/`.
To serve it, set `MODEL_PATH=models/resnet_real_fake/best.pth`. Do not evaluate on training images or
claim performance beyond the measured held-out data and generators.

The verified local GenImage subset can be trained directly from its manifest. This example uses the cached
ImageNet ResNet-50 weights and freezes the backbone while fitting the binary classifier head; the new output
directory does not replace the synthetic demo checkpoint:
```bash
.venv/bin/python -m training.train_resnet \
  --manifest dataset/manifests/final_dataset_genimage.csv \
  --data_root dataset/raw/genimage \
  --tag genimage_resnet50_real \
  --dataset_name "GenImage (Stable Diffusion V1.4)" \
  --model_version 1.0 \
  --arch resnet50 --freeze head --epochs 5 --batch_size 16 \
  --num_workers 4 --device cpu
```
The trainer records the dataset and version in checkpoint metadata, and writes held-out metrics and plots to
`results/`. It embeds the held-out metrics in the checkpoint for display in the Model Information view. This dataset
contains one generator, so these results do not establish unseen-generator or face-deepfake performance.
The completed run evaluated 2,000 held-out samples (accuracy 0.762, precision 0.8032, recall 0.6940, F1 0.7446,
ROC-AUC 0.8415).

## 3. Real experiment with GenImage
1. Check the official GenImage licence and archive sizes before downloading. Keep archive parts
   outside the project in a dedicated subfolder of `~/gi_tmp`. Process one generator at a time:
   Official sources: [GenImage repository](https://github.com/GenImage-Dataset/GenImage) and
   [dataset archives](https://drive.google.com/drive/folders/1jGt10bwTbhEZuGXLyvrCuxOI0cBqQ1FS).
   The dataset is CC BY-NC-SA 4.0 with additional non-commercial-only terms; use it only for
   non-commercial academic research and follow the published terms.
   ```bash
   export VERIFICATION_REPORT=dataset/manifests/verification_report_genimage.csv
   bash scripts/process_generator.sh "Stable Diffusion V1.4" ~/gi_tmp/sdv14_parts
   ```
   The script checks space, extracts split ZIP parts, copies 3,000 images per class from `train/`
   and 1,000 per class from `val/`, runs dataset verification, then displays the exact paths and
   asks before deleting archive parts and the extracted copy. Repeat in order for `ADM`, `BigGAN`,
   then `Midjourney`, using a separate archive subfolder each time. Do not pass the project root or
   `dataset/raw/genimage` as the archive folder. The retained layout is
   `dataset/raw/genimage/<Generator>/{train,val}/{ai,nature}/`.
   Train on *Stable Diffusion V1.4*; evaluate the other generators as unseen. The real-data workflow writes separate `verification_report_genimage.csv` and `final_dataset_genimage.csv` manifests so it does not replace the synthetic smoke-test manifests.
2. Run everything:
   ```bash
   bash scripts/run_pipeline.sh "Stable Diffusion V1.4" ADM Midjourney BigGAN
   ```
   or step by step (see the script). Use `MAX_PER_CLASS=3000` first. On Colab use `notebooks/Deepfake_AI_Detection_Colab.ipynb`.
3. Outputs: `models/<name>/best.pth`, `results/*.csv|png` (comparison, generalization, robustness, Grad-CAM).

**Manifest paths are relative to `--data_root`**, so the same `final_dataset.csv` works on Ubuntu and Colab (no path rewriting).

### Splits
Training generator: official `train` -> 80/20 (train/val), official `val` -> `test`. Other generators' `val` -> `unseen_test`
(never trained on). Corrupt files, exact duplicates (SHA-256) and label-conflicts are excluded. Seed 42.

### Ablations (Phase 6-7 research questions)
```bash
python -m training.train_fusion --tag fusion_dct  --freq_mode dct
python -m training.train_fusion --tag fusion_crop --resize_mode crop             # keep native pixels
python -m training.train_fusion --tag fusion_aug  --robust_aug                    # JPEG/blur/resize/noise training augmentation
python -m evaluation.robustness_test --checkpoints models/fusion/best.pth models/fusion_aug/best.pth
```

## 4. Run the application
Build the React web interface once before starting FastAPI:
```bash
cd frontend && npm install && npm run build && cd ..
```

Copy `.env.example` to `.env` and export its values in your shell if you want to configure the service. The default local history database is `data/verity_history.sqlite3`; it stores filenames and result metadata only, never uploaded image bytes.

For frontend development with hot reload, run the API on port 8002, then run `npm run dev` in `frontend/`.
Vite proxies `/health`, `/model`, `/predict`, `/history`, `/api`, and API documentation requests to port 8002. Set
`VITE_API_BASE_URL` to use a different API origin.

The web interface remains available without trained weights. With the synthetic demo checkpoint it records
the analysis attempt but explicitly provides no authenticity verdict. With no checkpoint, prediction returns
`503 MODEL_UNAVAILABLE`.
```bash
./scripts/run_app.sh
```
Web UI: http://127.0.0.1:8002 · Swagger: http://127.0.0.1:8002/docs · Health: `/health`.
```bash
curl -F "file=@some.jpg" "http://127.0.0.1:8002/predict?explain=false"
```
The local launcher defaults to the included GenImage checkpoint. To run it:
```bash
./scripts/run_app.sh
```
To explicitly run the no-verdict synthetic demo instead, set `MODEL_PATH=models/synthetic_demo/best.pth`.
For another trained checkpoint, point `MODEL_PATH` at an output produced by `training.train_imagefolder` or the training
modules. The frequency and fusion modules are available for further experiments but have not been trained/evaluated on
this real dataset in the completed run.
Optional gateway: `cd springboot_backend && DETECTOR_URL=http://127.0.0.1:8002 mvn spring-boot:run` -> `POST http://localhost:8080/api/detect`, `GET /api/history`.
FastAPI history is available through `GET /history`, `DELETE /history/{id}`, and `DELETE /history`. The versioned API
also provides `GET /model/status`, `POST /api/v1/analyze`, paginated `GET /api/v1/history`, individual history
retrieval/deletion, and `GET /api/v1/statistics`. Both production prediction endpoints use
`MODEL_CONFIDENCE_THRESHOLD` (default `0.65`) to mark low-confidence predictions inconclusive; this is a decision
threshold, not a calibration guarantee.

### Docker deployment
The container is configured to load the included trained GenImage checkpoint (same one-generator research limits
apply). The Docker setup has not been validated in an installed Docker environment:

```bash
docker compose up --build
```

Open `http://localhost:8002`. To serve a real trained checkpoint, mount or build it into
`/app/models` and set `MODEL_PATH` to the checkpoint path in `docker-compose.yml`.
To explicitly run the no-verdict demo, override `MODEL_PATH` to
`/app/models/synthetic_demo/best.pth`. Do not present the synthetic demo as a trained detector.

To include the optional Spring Boot gateway:

```bash
docker compose --profile gateway up --build
```

## Common errors
| Error | Fix |
|---|---|
| `Cannot read image .../dataset/raw/genimage/...` | wrong `--data_root` (manifest paths are relative to it) |
| `Could not load pretrained resnet50 weights` | no internet -> add `--no_pretrained` (or download once) |
| `CUDA out of memory` | `--batch_size 16`, `--amp`, `--arch resnet18` |
| `Loss is NaN/Inf` | lower `--lr`, check images |
| API returns 503 `MODEL_UNAVAILABLE` | train first or set `MODEL_PATH` |
| Cross-generator accuracy collapses | expected research finding - report it; try `--robust_aug`, `--resize_mode crop`, fusion |

## Scientific cautions
* GenImage real/fake images differ in size/format/JPEG state - run `python tests/check_distribution.py` and discuss bias.
* Resizing to 224 removes high-frequency traces; compare `--resize_mode resize` vs `crop`.
* Always judge generalization on generators absent from training; report AUC *and* accuracy (thresholds shift across generators).
* Grad-CAM shows where the model looked, not proof of what is fake.



### Start the app

From the project folder, run `./start.sh`. It starts the API and frontend together and prints the frontend URL.
Press Ctrl+C to stop. The launcher finds the project directory automatically and checks that the Python
environment, frontend dependencies, and model checkpoint are present. If setup is needed, use the setup
steps above first. To use a different trained checkpoint, run `MODEL_PATH=/path/to/best.pth ./start.sh`.

# stop server
sudo fuser -v 5173/tcp
sudo kill <PID>


# Backend Run Command
cd ~/Downloads/Deepfake_AI_Detection
source .venv/bin/activate
export MODEL_PATH="$PWD/models/genimage_resnet50_real/best.pth"
python -m uvicorn fastapi_service.main:app --host 127.0.0.1 --port 8002

# Frontend Run Command 
cd ~/Downloads/Deepfake_AI_Detection/frontend
npm run dev -- --host 127.0.0.1 --port 5173

