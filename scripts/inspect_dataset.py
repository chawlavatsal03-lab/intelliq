from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/olist")


def inspect_dataset(file_path: Path) -> None:
    df = pd.read_csv(file_path)

    print(f"\n{'=' * 70}")
    print(f"DATASET: {file_path.name}")
    print(f"{'=' * 70}")

    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Duplicate Rows: {df.duplicated().sum():,}")
    print(f"Memory Usage: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

    print("\nCOLUMN PROFILING")
    print("-" * 70)

    for column in df.columns:
        missing_count = df[column].isna().sum()
        missing_percentage = (missing_count / len(df)) * 100
        unique_count = df[column].nunique()

        print(f"\nColumn: {column}")
        print(f"Data Type: {df[column].dtype}")
        print(f"Unique Values: {unique_count:,}")
        print(f"Missing Values: {missing_count:,} ({missing_percentage:.2f}%)")


def main():
    for file_path in DATA_DIR.glob("*.csv"):
        inspect_dataset(file_path)


if __name__ == "__main__":
    main()