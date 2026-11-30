import json
from pathlib import Path

import pandas as pd


class ReportGenerator:
    """Generate and export INTELLIQ analysis reports."""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _prepare_path(self, filename: str) -> Path:
        """Create parent directories for an output file."""
        file_path = self.output_dir / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        return file_path

    def export_dataframe(
        self,
        df: pd.DataFrame,
        filename: str,
    ) -> Path:
        """Export any DataFrame to CSV."""
        file_path = self._prepare_path(filename)
        df.to_csv(file_path, index=False)
        return file_path

    def export_cleaned_data(
        self,
        df: pd.DataFrame,
        filename: str = "cleaned_data.csv",
    ) -> Path:
        """Export cleaned data to CSV."""
        file_path = self._prepare_path(filename)
        df.to_csv(file_path, index=False)
        return file_path

    def export_revenue_ranking(
        self,
        ranking: pd.DataFrame,
        filename: str = "revenue_ranking.csv",
    ) -> Path:
        """Export revenue ranking to CSV."""
        file_path = self._prepare_path(filename)
        ranking.to_csv(file_path, index=False)
        return file_path

    def export_sector_report(
        self,
        sector_data: pd.DataFrame,
        filename: str = "sector_revenue.csv",
    ) -> Path:
        """Export sector-level data to CSV."""
        file_path = self._prepare_path(filename)
        sector_data.to_csv(file_path, index=False)
        return file_path

    def export_json_report(
        self,
        report: dict,
        filename: str = "analysis_report.json",
    ) -> Path:
        """Export analysis results to JSON."""
        file_path = self._prepare_path(filename)

        serializable_report = {}

        for key, value in report.items():
            if isinstance(value, pd.DataFrame):
                serializable_report[key] = value.to_dict(orient="records")
            elif isinstance(value, pd.Series):
                serializable_report[key] = value.to_dict()
            else:
                serializable_report[key] = value

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                serializable_report,
                file,
                indent=4,
                ensure_ascii=False,
                default=str,
            )

        return file_path