from pathlib import Path
import logging
import pandas as pd
from intelliq.ingestion.base import BaseIngestor
from intelliq.logging import setup_logger


class CSVIngestor(BaseIngestor):
    """Ingest and validate the basic structure of CSV source files."""
    def __init__(self):
        self.logger = setup_logger()

    def ingest(self, source: str) -> pd.DataFrame:
        file_path = Path(source)
        self.logger.info("CSV ingestion started | Source: %s", file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"CSV source not found: {file_path}")
        if not file_path.is_file():
            raise ValueError(f"CSV source is not a file: {file_path}")
        if file_path.suffix.lower() != ".csv":
            raise ValueError(f"Expected a .csv file, received: {file_path.suffix}")
        if file_path.stat().st_size == 0:
            raise ValueError(f"CSV source is empty: {file_path}")
        try:
            df = pd.read_csv(file_path)
        except pd.errors.EmptyDataError as exc:
            raise ValueError(f"CSV contains no readable header or data: {file_path}") from exc
        except pd.errors.ParserError as exc:
            raise ValueError(f"Unable to parse CSV source: {file_path}. Details: {exc}") from exc
        except UnicodeDecodeError as exc:
            raise ValueError(f"CSV encoding could not be decoded: {file_path}. Details: {exc}") from exc
        if df.columns.empty or len(df.columns) == 0:
            raise ValueError(f"CSV contains no columns: {file_path}")
        self.logger.info("CSV ingestion completed | Rows: %d | Columns: %d", len(df), len(df.columns))
        return df
