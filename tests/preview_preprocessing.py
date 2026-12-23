"""Save a 2x2 preview of preprocessed images to dataset/manifests/preprocessing_preview.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ml_model.genimage_dataset import GenImageDataset
from ml_model.image_preprocessing import denormalize

ds = GenImageDataset("dataset/manifests/final_dataset.csv", "train", max_samples=4)
fig, axes = plt.subplots(2, 2, figsize=(6, 6))
for ax, i in zip(axes.flat, range(len(ds))):
    x, y = ds[i]; ax.imshow(denormalize(x)); ax.set_title("AI-generated" if y else "Real"); ax.axis("off")
fig.tight_layout(); fig.savefig("dataset/manifests/preprocessing_preview.png", dpi=120); print("saved preview")
