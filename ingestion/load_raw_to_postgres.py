import os
import pandas as pd
from sqlalchemy import create_engine, inspect, text

engine = create_engine(f"postgresql+psycopg2://airbnb:airbnb@{os.getenv('PG_HOST', 'localhost')}:5432/airbnb")

df = pd.read_parquet("data/parquet/listings.parquet")
print(f"Read {len(df):,} rows, {len(df.columns)} columns")

with engine.begin() as conn:
    conn.execute(text("create schema if not exists raw"))

# Idempotent load: never DROP the table, because dbt views depend on it.
# First run creates it; later runs truncate and append (all columns are text).
if inspect(engine).has_table("listings", schema="raw"):
    with engine.begin() as conn:
        conn.execute(text("truncate table raw.listings"))
    mode = "append"
else:
    mode = "fail"

df.to_sql("listings", engine, schema="raw", if_exists=mode,
          index=False, chunksize=2000, method="multi")

with engine.connect() as conn:
    n = conn.execute(text("select count(*) from raw.listings")).scalar()
print(f"raw.listings now has {n:,} rows")
