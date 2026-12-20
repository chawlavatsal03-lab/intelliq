"""Verify PostgreSQL raw-table counts against source CSV files."""

import csv

from sqlalchemy import text

from intelliq.database.connection import get_engine
from intelliq.database.loader import DATASETS, DATA_DIRECTORY, SCHEMA


def count_csv_rows(path):
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return sum(1 for _ in csv.reader(file)) - 1


def main():
    engine = get_engine()
    total_source = 0
    total_database = 0
    failures = []

    try:
        with engine.connect() as connection:
            print("\nINTELLIQ INGESTION RECONCILIATION")
            print("=" * 72)

            for table, filename in DATASETS.items():
                source_count = count_csv_rows(DATA_DIRECTORY / filename)
                database_count = connection.execute(
                    text(f'SELECT COUNT(*) FROM "{SCHEMA}"."{table}"')
                ).scalar_one()

                status = "PASS" if source_count == database_count else "FAIL"

                print(
                    f"{table:<42} CSV={source_count:>10,} "
                    f"DB={database_count:>10,} [{status}]"
                )

                total_source += source_count
                total_database += database_count

                if source_count != database_count:
                    failures.append(table)

            print("=" * 72)
            print(f"CSV TOTAL:      {total_source:,}")
            print(f"DATABASE TOTAL: {total_database:,}")
            print(f"RESULT: {'PASS' if not failures else 'FAIL'}")

            if failures:
                raise SystemExit(f"Count mismatches: {failures}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
