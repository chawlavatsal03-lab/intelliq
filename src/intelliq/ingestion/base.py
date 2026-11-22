
"""
INTELLIQ - Base Ingestion Interface

Defines the common contract for all data ingestion connectors.
"""

from abc import ABC, abstractmethod

import pandas as pd


class BaseIngestor(ABC):
    """
    Abstract base class for all INTELLIQ data ingestors.
    """

    @abstractmethod
    def ingest(self, source: str) -> pd.DataFrame:
        """
        Extract data from a specified source.

        Args:
            source: Path, URL, or identifier of the data source.

        Returns:
            A pandas DataFrame containing the extracted data.
        """
        pass
