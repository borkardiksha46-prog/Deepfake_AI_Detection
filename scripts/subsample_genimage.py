"""Copy a seeded subset from one extracted GenImage generator."""

import argparse
import random
import shutil
import sys
from pathlib import Path

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
SPLITS = ("train", "val")
CLASSES = ("ai", "nature")


def main():
    parser = argparse.ArgumentParser(
        description="Copy a reproducible subset without changing source images."
    )
    parser.add_argument("--src", required=True, help="Extracted generator folder")
    parser.add_argument("--dst", required=True, help="New output generator folder")
    parser.add_argument(
        "--train", type=int, default=3000, help="Images per class from train/"
    )
    parser.add_argument(
        "--val", type=int, default=1000, help="Images per class from val/"
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.train <= 0 or args.val <= 0:
        sys.exit("ERROR: --train and --val must both be positive integers.")

    src = Path(args.src).expanduser().resolve()
    dst = Path(args.dst).expanduser().resolve()
    if not src.is_dir():
        sys.exit(f"ERROR: source folder not found: {src}")
    if src == dst or src in dst.parents or dst in src.parents:
        sys.exit("ERROR: source and destination folders must not overlap.")
    if dst.exists():
        sys.exit(f"ERROR: destination already exists; refusing to overwrite: {dst}")

    counts = {"train": args.train, "val": args.val}
    selections = {}
    rng = random.Random(args.seed)

    for split in SPLITS:
        for label in CLASSES:
            source_dir = src / split / label
            if not source_dir.is_dir():
                sys.exit(f"ERROR: required folder not found: {source_dir}")
            files = sorted(
                path
                for path in source_dir.rglob("*")
                if path.is_file()
                and not path.is_symlink()
                and path.suffix.lower() in EXTENSIONS
            )
            requested = counts[split]
            if len(files) < requested:
                sys.exit(
                    f"ERROR: {source_dir} has {len(files)} supported images; "
                    f"{requested} required."
                )
            selections[(split, label)] = rng.sample(files, requested)

    try:
        for (split, label), files in selections.items():
            source_dir = src / split / label
            target_dir = dst / split / label
            for source_file in files:
                relative_path = source_file.relative_to(source_dir)
                target_file = target_dir / relative_path
                target_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_file, target_file)
            print(f"{split}/{label}: copied {len(files)} images")
    except OSError as error:
        sys.exit(
            f"ERROR: could not finish copying to {dst}: {error}. "
            "Any partial output was left untouched."
        )

    print(f"Subset saved to: {dst}")


if __name__ == "__main__":
    main()
