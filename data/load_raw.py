"""Step 1: load the Kaggle CSV into Postgres, unchanged.

Run from the repo root:   uv run python data/load_raw.py

Every value is stored as text, exactly as it is in the CSV, so the clean tables can
always be rebuilt from here. We add only one column: raw_row, the row number in the
CSV (starting at 1). It becomes the listing ID in the clean tables.
"""

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

CSV_FILE = Path(__file__).parent / "raw" / "cars_details_merges.csv"
TABLE = "raw_listings"


def main() -> None:
    load_dotenv()
    engine = create_engine(os.environ["DATABASE_URL"])

    # dtype=str and keep_default_na=False keep every value as the exact text in the file
    df = pd.read_csv(CSV_FILE, dtype=str, keep_default_na=False)
    df.insert(0, "raw_row", range(1, len(df) + 1))

    # if_exists="replace" drops the old table first, so running this twice is safe
    df.to_sql(TABLE, engine, if_exists="replace", index=False, chunksize=2000)
    print(f"Loaded {len(df):,} rows and {len(df.columns)} columns into {TABLE}.")


if __name__ == "__main__":
    main()
