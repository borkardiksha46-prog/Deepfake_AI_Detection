"""Create a TINY SYNTHETIC dataset in GenImage folder layout - for smoke-testing the code only.

!! Results on this data mean nothing scientifically. Use the real GenImage for experiments. !!
"nature" = smooth random blobs; "ai" = same + periodic upsampling-like grid pattern whose
strength/period differs per generator.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

GENS = {"Stable Diffusion V1.4": 8, "ADM": 4, "BigGAN": 6, "Midjourney": 5}


def make(rng, size, fake, period):
    base = rng.random((size // 8, size // 8, 3)).astype(np.float32)
    img = np.asarray(Image.fromarray((base * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)).astype(np.float32)
    if fake:
        yy, xx = np.mgrid[0:size, 0:size]
        img += 18 * np.sin(2 * np.pi * xx / period)[..., None] * np.sin(2 * np.pi * yy / period)[..., None]
    img += rng.normal(0, 3, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dataset/raw/genimage_synthetic")
    ap.add_argument("--n_train", type=int, default=60)
    ap.add_argument("--n_val", type=int, default=20)
    ap.add_argument("--size", type=int, default=128)
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    for gen, period in GENS.items():
        for split, n in (("train", a.n_train), ("val", a.n_val)):
            for cls in ("ai", "nature"):
                d = Path(a.out) / gen / split / cls
                d.mkdir(parents=True, exist_ok=True)
                for i in range(n):
                    img = make(rng, a.size, cls == "ai", period)
                    img.save(d / f"{gen[:3]}_{split}_{cls}_{i:04d}.png")
    print("Synthetic dataset written to", a.out)


if __name__ == "__main__":
    main()
