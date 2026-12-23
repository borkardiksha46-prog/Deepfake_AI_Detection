# Phase 1 - Planning (draft to refine with your guide)
**Title:** A Robust and Generalizable Framework for Deepfake and AI-Generated Image Detection Using Spatial and Frequency-Domain Feature Fusion

## Problem statement
Detectors trained on one generator often fail on unseen generators and on compressed/resized images (social media). We study whether fusing spatial (ResNet) and frequency (FFT/DCT) features, with degradation-aware training, improves cross-generator and robustness performance, and whether Grad-CAM can explain predictions.

## Research gap
High in-distribution accuracy does not imply generalization. Frequency cues may transfer across generators but are fragile to compression/resizing; spatial features are semantically rich but generator-specific. Their combination under controlled degradation is the angle of this work (to be validated by your experiments, not assumed).

## Objectives
1. Build a clean, leakage-free GenImage pipeline. 2. Baselines: CNN, ResNet50. 3. Frequency model (FFT/DCT). 4. Fusion model. 5. Evaluate on unseen generators and JPEG/resize/blur/noise. 6. Grad-CAM explanations. 7. Deployable FastAPI service + web UI.

## Scope
In: still images, GenImage generators. Out (future): video, audio-visual, adversarial robustness, edge deployment.

## Related work to read (from your roadmap)
CNNDetection (Wang et al., 2020); Frank et al. (2020, frequency artifacts); UnivFD (Ojha et al., 2023); DIRE (2023); NPR (2024); GenImage benchmark. Verify every citation yourself before using it in the report.
