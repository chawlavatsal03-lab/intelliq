from pathlib import Path

import pandas as pd

from intelliq.ingestion.base import BaseIngestor


class CSVIngestor(BaseIngestor):
    """Ingest data from CSV files."""

    def ingest(self, source: str) -> pd.DataFrame:
        """
        Read a CSV file and return its contents as a DataFrame.

        Args:
            source: Path to the CSV file.

        Returns:
            DataFrame containing the ingested data.
        """
        file_path = Path(source)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if file_path.suffix.lower() != ".csv":
            raise ValueError("Source file must have a .csv extension")

        return pd.read_csv(file_path)