import json
from pathlib import Path
import pandas as pd
from intelliq.logging import setup_logger


class ReportGenerator:
    """Write INTELLIQ outputs with directory creation and atomic file replacement."""
    def __init__(self, output_dir="reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = setup_logger()
    def _prepare_path(self, filename):
        file_path = self.output_dir / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        return file_path
    def _atomic_write_dataframe(self, df, file_path):
        temp_path = file_path.with_name(file_path.name + ".tmp")
        try:
            df.to_csv(temp_path, index=False)
            temp_path.replace(file_path)
        except Exception:
            if temp_path.exists():
                temp_path.unlink()
            self.logger.exception("CSV export failed | Path: %s", file_path)
            raise
        self.logger.info("CSV export completed | Path: %s", file_path)
        return file_path
    def export_dataframe(self, df, filename):
        return self._atomic_write_dataframe(df, self._prepare_path(filename))
    def export_cleaned_data(self, df, filename="cleaned_data.csv"):
        return self.export_dataframe(df, filename)
    def export_revenue_ranking(self, df, filename="revenue_ranking.csv"):
        return self.export_dataframe(df, filename)
    def export_sector_report(self, df, filename="sector_report.csv"):
        return self.export_dataframe(df, filename)
    def export_json_report(self, report, filename="analysis_report.json"):
        file_path = self._prepare_path(filename)
        temp_path = file_path.with_name(file_path.name + ".tmp")
        serializable_report = {}
        for key, value in report.items():
            if isinstance(value, pd.DataFrame):
                serializable_report[key] = value.to_dict(orient="records")
            elif isinstance(value, pd.Series):
                serializable_report[key] = value.to_dict()
            else:
                serializable_report[key] = value
        try:
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(serializable_report, file, indent=4, ensure_ascii=False, default=str)
            temp_path.replace(file_path)
        except Exception:
            if temp_path.exists():
                temp_path.unlink()
            self.logger.exception("JSON export failed | Path: %s", file_path)
            raise
        self.logger.info("JSON export completed | Path: %s", file_path)
        return file_path
