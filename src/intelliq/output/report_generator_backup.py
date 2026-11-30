import json
from pathlib import Path

import pandas as pd


class ReportGenerator:
    """Generate and export INTELLIQ analysis reports."""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_cleaned_data(
        self,
        df: pd.DataFrame,
        filename: str = "cleaned_data.csv"
    ):
        file_path = self.output_dir / filename
        df.to_csv(file_path, index=False)
        return file_path

    def export_revenue_ranking(
        self,
        ranking: pd.DataFrame,
        filename: str = "revenue_ranking.csv"
    ):
        file_path = self.output_dir / filename
        ranking.to_csv(file_path, index=False)
        return file_path

    def export_sector_report(
        self,
        sector_data: pd.DataFrame,
        filename: str = "sector_revenue.csv"
    ):
        file_path = self.output_dir / filename
        sector_data.to_csv(file_path, index=False)
        return file_path

    def export_json_report(
        self,
        report: dict,
        filename: str = "analysis_report.json"
    ):
        file_path = self.output_dir / filename

        serializable_report = {}

        for key, value in report.items():
            if isinstance(value, pd.DataFrame):
                serializable_report[key] = value.to_dict(orient="records")
            else:
                serializable_report[key] = value

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                serializable_report,
                file,
                indent=4,
                default=str
            )

        return file_path