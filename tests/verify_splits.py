"""Phase 2: sanity-check final_dataset.csv. Exit code 1 on any failure."""
import argparse
import sys
import pandas as pd
from ml_model.utils import DEFAULT_MANIFEST

parser = argparse.ArgumentParser(description="Check dataset split balance and leakage.")
parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
args = parser.parse_args()

df = pd.read_csv(args.manifest)
print("Total records:", len(df)); print(df.final_split.value_counts())
print(df.groupby(["final_split", "class"]).size().unstack(fill_value=0))
problems = []
if df.isnull().any().any(): problems.append("missing values")
if df.sha256.duplicated().any(): problems.append("duplicate hashes -> leakage")
if df.path.duplicated().any(): problems.append("duplicate paths")
for s in ("train", "val", "test"):
    if df[df.final_split == s].label.nunique() < 2: problems.append(f"split {s} missing a class")
tr = set(df[df.final_split == "train"].sha256)
if tr & set(df[df.final_split != "train"].sha256): problems.append("train/other overlap")
print("\nRESULT:", "FAILED - " + "; ".join(problems) if problems else "all checks passed")
sys.exit(1 if problems else 0)
