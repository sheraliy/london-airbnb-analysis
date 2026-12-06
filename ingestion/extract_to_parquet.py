"""Extract step: raw Inside Airbnb CSV -> Parquet (all columns kept as text).

Keeping every column as a string preserves the raw layer contract
(exact copy of the source); typing happens later in dbt.
"""
import sys
from pathlib import Path

import pandas as pd

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw/listings.csv.gz")
DST = Path(sys.argv[2] if len(sys.argv) > 2 else "data/parquet/listings.parquet")

df = pd.read_csv(SRC, dtype=str)
print(f"Read {len(df):,} rows, {len(df.columns)} columns from {SRC}")

DST.parent.mkdir(parents=True, exist_ok=True)
df.to_parquet(DST, index=False, compression="snappy")
print(f"Wrote {DST} ({DST.stat().st_size / 1e6:.1f} MB)")
