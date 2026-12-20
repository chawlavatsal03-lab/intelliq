"""Chunked CSV ingestion into the INTELLIQ PostgreSQL raw schema."""

from pathlib import Path

import pandas as pd
from sqlalchemy import text

from intelliq.database.connection import get_engine


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIRECTORY = PROJECT_ROOT / "data" / "olist"
SCHEMA = "raw"
CHUNK_SIZE = 25_000

DATASETS = {
    "olist_customers_dataset": "olist_customers_dataset.csv",
    "olist_geolocation_dataset": "olist_geolocation_dataset.csv",
    "olist_orders_dataset": "olist_orders_dataset.csv",
    "olist_order_items_dataset": "olist_order_items_dataset.csv",
    "olist_order_payments_dataset": "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset": "olist_order_reviews_dataset.csv",
    "olist_products_dataset": "olist_products_dataset.csv",
    "olist_sellers_dataset": "olist_sellers_dataset.csv",
    "product_category_name_translation": "product_category_name_translation.csv",
}


def load_csv(
    file_path: Path,
    table_name: str,
    chunksize: int = CHUNK_SIZE,
) -> int:
    """Load one CSV into PostgreSQL and return the inserted row count."""
    if table_name not in DATASETS:
        raise ValueError(f"Unsupported dataset table: {table_name}")

    if not file_path.is_file():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    engine = get_engine()
    total_rows = 0
    first_chunk = True

    try:
        with engine.begin() as connection:
            connection.execute(
                text('CREATE SCHEMA IF NOT EXISTS "raw"')
            )

        for chunk in pd.read_csv(file_path, chunksize=chunksize):
            chunk.to_sql(
                name=table_name,
                con=engine,
                schema=SCHEMA,
                if_exists="replace" if first_chunk else "append",
                index=False,
                chunksize=5_000,
                method="multi",
            )
            total_rows += len(chunk)
            first_chunk = False

        if first_chunk:
            raise ValueError(f"Dataset is empty: {file_path}")

        return total_rows
    finally:
        engine.dispose()


def load_all_datasets() -> dict[str, int]:
    """Load all registered Olist datasets into PostgreSQL."""
    results = {}

    for table_name, filename in DATASETS.items():
        file_path = DATA_DIRECTORY / filename
        print(f"Loading {filename}...")

        rows = load_csv(file_path, table_name)
        results[table_name] = rows

        print(f"  Loaded {rows:,} rows into {SCHEMA}.{table_name}")

    return results


if __name__ == "__main__":
    summary = load_all_datasets()
    print("\nINTELLIQ RAW INGESTION SUMMARY")
    print("-" * 40)

    for table, rows in summary.items():
        print(f"{table}: {rows:,}")

    print("-" * 40)
    print(f"Total rows loaded: {sum(summary.values()):,}")

