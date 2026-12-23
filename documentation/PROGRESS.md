# Project progress log
| Phase | Status | Verified by | Notes |
|---|---|---|---|
| 1 Planning | Drafted | `documentation/phase1_planning.md` | Final title/objectives still need supervisor approval. |
| 2 Environment + dataset | Verified | `tests/check_environment.py`, dataset verification/split reports | 8,000 valid SD v1.4 samples: 4,800 train, 1,200 validation, 2,000 test; balanced classes. Other generators remain pending. |
| 3 Baseline CNN | Not run on real data | `training.train_baseline` exists | No baseline-CNN comparison result is claimed. |
| 4 ResNet-50 | Trained and held-out evaluated | `models/genimage_resnet50_real/best.pth`, `results/genimage_resnet50_real_results.csv` | Five CPU epochs; ImageNet-pretrained backbone frozen, classifier head trained. Accuracy 0.762, precision 0.8032, recall 0.6940, F1 0.7446, ROC-AUC 0.8415 on n=2,000. |
| 5 Frequency model | Code available; real-data experiment pending | `training.train_frequency` | No real-data metrics claimed. |
| 6 Spatial/frequency fusion | Code available; real-data experiment pending | `training.train_fusion` | The delivered checkpoint is ResNet-only, not a trained fusion model. |
| 7 Generalization/robustness | Pending | `evaluation.*` | No unseen-generator, compression, or robustness result claimed. |
| 8 Grad-CAM | Code available; real-model explanation not validated | `explainability.*` | Explanations must not be interpreted as proof. |
| 9 API | Live with trained checkpoint | `GET /health`, `/model/status`, `/api/v1/analyze`, history/statistics | CPU inference succeeded. A low-confidence sample returned INCONCLUSIVE as configured; test history record was deleted afterward. |
| 10 Frontend | Production build and browser check passed | `cd frontend && npm run build`; local UI | Model Information shows the held-out metrics and dataset; workspace and history render. |
| 11 Testing | 50 tests passed | `.venv/bin/pytest -q` | Test suite uses small fixtures; it does not prove generalization. |
| 12 Report/paper | In progress | `results/` and this log | Report actual metrics with the one-generator/head-only limitations. |

The reported test metrics are accuracy 76.2%, precision 80.3%, recall 69.4%, F1 74.5%, and ROC-AUC 84.2%. The held-out
split is from the same Stable Diffusion V1.4 source as training. These numbers do not establish performance on other
generators, face deepfakes, or edited/compressed images.

An exploratory check on two user-supplied AI images produced AI scores of 48.5% and 39.3%, respectively; both were
inconclusive and the model leaned real. On the in-domain validation split, changing the AI decision cutoff to 0.35
would raise recall to 96.7% but lower precision to 60.0% and accuracy to 66.1% (387 of 600 real images flagged as AI).
The default was therefore not lowered to force these two outputs. Better generalization requires additional labeled
images from multiple generators and independent evaluation.
