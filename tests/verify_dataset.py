"""Phase 2: verify every image, hash it, flag duplicates and label conflicts.

GenImage layout expected:  <ROOT>/<Generator>/{train,val}/{ai,nature}/*.ext
Paths stored in the report are RELATIVE to --data_root, so the same manifest works on Ubuntu and Colab.

  python tests/verify_dataset.py --data_root dataset/raw/genimage --generators "Stable Diffusion V1.4" ADM
"""
import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd
from PIL import Image, UnidentifiedImageError
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml_model.utils import DEFAULT_DATA_ROOT, MANIFEST_DIR  # noqa: E402

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
CLASSES = {"ai", "nature"}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_image(path: Path):
    """Returns (valid, reason, width, height, format)."""
    try:
        if path.stat().st_size == 0:
            return False, "Empty file", None, None, None
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im.load()
            w, h = im.size
            fmt = im.format
        if w < 32 or h < 32:
            return False, "Image too small", w, h, fmt
        return True, "Valid", w, h, fmt
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as e:
        return False, f"{type(e).__name__}: {e}", None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_root", default=str(DEFAULT_DATA_ROOT))
    ap.add_argument("--generators", nargs="*", help="Generator folders (first one = training generator). Default: all.")
    ap.add_argument("--max_per_class", type=int, default=0, help="Limit images per (generator, split, class) for quick runs")
    ap.add_argument("--output", default=str(MANIFEST_DIR / "verification_report.csv"))
    a = ap.parse_args()

    root = Path(a.data_root)
    if not root.is_dir():
        sys.exit(f"ERROR: data_root not found: {root}")
    gens = a.generators or sorted(p.name for p in root.iterdir() if p.is_dir())
    missing = [g for g in gens if not (root / g).is_dir()]
    if missing:
        sys.exit(f"ERROR: generator folder(s) not found under {root}: {missing}")

    rows = []
    for gen in gens:
        for split in ("train", "val"):
            for cls in sorted(CLASSES):
                folder = root / gen / split / cls
                if not folder.is_dir():
                    print(f"WARNING: missing folder {folder}")
                    continue
                files = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)
                if a.max_per_class and len(files) > a.max_per_class:
                    files = files[:: max(1, len(files) // a.max_per_class)][: a.max_per_class]
                for f in tqdm(files, desc=f"{gen}/{split}/{cls}", leave=False):
                    ok, reason, w, h, fmt = verify_image(f)
                    rows.append(dict(path=f.relative_to(root).as_posix(), generator=gen, orig_split=split, **{"class": cls},
                                     valid=ok, reason=reason, width=w, height=h, format=fmt,
                                     size_bytes=f.stat().st_size, sha256=sha256_of(f) if ok else None))
    if not rows:
        sys.exit("ERROR: no image files found. Check --data_root and folder names.")

    df = pd.DataFrame(rows)
    ok = df["valid"]
    n_cls = df[ok].groupby("sha256")["class"].nunique()
    conflict_hashes = set(n_cls[n_cls > 1].index)
    df["conflict"] = df["sha256"].isin(conflict_hashes)
    df["duplicate"] = False
    cand = df[ok & ~df["conflict"]]
    df.loc[cand.index[cand["sha256"].duplicated(keep="first")], "duplicate"] = True  # first occurrence (training generator first) is kept

    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.output, index=False)
    print("\n========== VERIFICATION SUMMARY ==========")
    print("Total files        :", len(df))
    print("Valid files        :", int(ok.sum()))
    print("Invalid files      :", int((~ok).sum()))
    print("Exact duplicates   :", int(df["duplicate"].sum()))
    print("Label conflicts    :", int(df["conflict"].sum()))
    print("Report saved       :", a.output)
    if not ok.all():
        print(df[~ok][["path", "reason"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
