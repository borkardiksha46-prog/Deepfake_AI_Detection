#!/usr/bin/env bash
# Full experiment pipeline. Usage:
#   bash scripts/run_pipeline.sh "Stable Diffusion V1.4" ADM Midjourney BigGAN
#   Optional env: DATA_ROOT=dataset/raw/genimage EPOCHS=10 MAX_PER_CLASS=3000
#                 VERIFICATION_REPORT=... MANIFEST=... EXTRA="--device cpu --arch resnet18"
set -euo pipefail
cd "$(dirname "$0")/.."
DATA_ROOT=${DATA_ROOT:-dataset/raw/genimage}; EPOCHS=${EPOCHS:-10}; MAX_PER_CLASS=${MAX_PER_CLASS:-0}; EXTRA=${EXTRA:-}
VERIFICATION_REPORT=${VERIFICATION_REPORT:-dataset/manifests/verification_report_genimage.csv}
MANIFEST=${MANIFEST:-dataset/manifests/final_dataset_genimage.csv}
GENS=("$@"); [ ${#GENS[@]} -eq 0 ] && GENS=("Stable Diffusion V1.4" ADM Midjourney BigGAN)
python tests/check_environment.py
python tests/verify_dataset.py --data_root "$DATA_ROOT" --generators "${GENS[@]}" --max_per_class "$MAX_PER_CLASS" --output "$VERIFICATION_REPORT"
python ml_model/prepare_splits.py --input "$VERIFICATION_REPORT" --output "$MANIFEST" --train_generator "${GENS[0]}"
python tests/verify_splits.py --manifest "$MANIFEST"
for m in baseline resnet frequency fusion; do
  python -m training.train_$m --tag "genimage_$m" --manifest "$MANIFEST" --epochs "$EPOCHS" --data_root "$DATA_ROOT" $EXTRA
done
CK="models/genimage_baseline/best.pth models/genimage_resnet/best.pth models/genimage_frequency/best.pth models/genimage_fusion/best.pth"
python -m evaluation.compare_models --tags genimage_baseline genimage_resnet genimage_frequency genimage_fusion
python -m evaluation.cross_generator_test --checkpoints $CK --manifest "$MANIFEST" --data_root "$DATA_ROOT" --output genimage_generalization_results.csv
python -m evaluation.robustness_test --checkpoints $CK --manifest "$MANIFEST" --data_root "$DATA_ROOT" --max_samples 1000 --output_csv genimage_robustness_results.csv --output_png genimage_robustness_comparison.png
python -m explainability.explain_prediction --checkpoint models/genimage_fusion/best.pth --manifest "$MANIFEST" --grid 8 --data_root "$DATA_ROOT"
echo "Done. See results/ and models/. Start the API with: uvicorn fastapi_service.main:app"
