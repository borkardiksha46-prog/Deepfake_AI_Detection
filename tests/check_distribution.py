"""Class balance + dataset-bias check (size / format / file size per class)."""
import pandas as pd
from ml_model.utils import DEFAULT_MANIFEST

df = pd.read_csv(DEFAULT_MANIFEST)
print("Class distribution:\n", df.groupby(["final_split", "generator", "class"]).size().unstack(fill_value=0))
print("\nBias check - mean image size / file size per class (large gaps = the model may learn dataset artefacts):")
print(df.groupby(["generator", "class"]).agg(w=("width", "mean"), h=("height", "mean"), kb=("size_bytes", lambda s: s.mean() / 1024),
                                              formats=("format", lambda s: ",".join(sorted(set(s))))).round(1))
