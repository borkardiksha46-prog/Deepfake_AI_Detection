# GenImage Dataset Information
* Dataset: GenImage (official release; check licence). Classes: `nature` -> 0 (real), `ai` -> 1 (AI-generated).
* Training generator: Stable Diffusion V1.4. Unseen generators: ADM, Midjourney, BigGAN, GLIDE (as available).
* Preparation: image verification (PIL decode, min 32 px), SHA-256 exact-duplicate removal, ai/nature label-conflict check, stratified 80/20 split of official train (seed 42), official val -> test, other generators' val -> unseen_test.
* Preprocessing: RGB, Resize 224x224 (or center-crop), ToTensor, ImageNet normalisation. Originals are never modified.
* Metrics: accuracy, precision, recall, F1, ROC-AUC, confusion matrix.
* Actual counts/results: **fill in after running** (`results/`, `python tests/check_distribution.py`).
