# Explainability report (fill after running `explain_prediction --grid 8`)
Method: Grad-CAM on the last conv stage (ResNet layer4 for spatial/fusion models). Output: `results/explanation_images/gradcam_examples.png`.
Evaluate: do highlights fall on plausible regions (textures, edges, faces) or on borders/background (possible dataset bias)? Limitations: coarse resolution (7x7 for ResNet), explains the spatial branch only, class-evidence not causal proof, may differ across generators.
