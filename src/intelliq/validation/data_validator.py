import pandas as pd
from intelliq.logging import setup_logger


class DataValidator:
    """Perform basic structural and data-quality validation."""
    def __init__(self):
        self.logger = setup_logger()

    def validate(self, df: pd.DataFrame) -> dict:
        if not isinstance(df, pd.DataFrame):
            raise TypeError("Input must be a pandas DataFrame.")
        results = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "missing_values": df.isnull().sum().to_dict(),
            "duplicate_rows": int(df.duplicated().sum()),
            "empty_dataset": df.empty,
            "validation_passed": True,
        }
        if df.empty or df.isnull().any().any() or df.duplicated().any():
            results["validation_passed"] = False
        if not results["validation_passed"]:
            self.logger.warning(
                "Validation failed | Rows: %d | Missing cells: %d | Duplicate rows: %d | Empty: %s",
                len(df), int(df.isnull().sum().sum()), int(df.duplicated().sum()), df.empty,
            )
        else:
            self.logger.info("Validation passed | Rows: %d | Columns: %d", len(df), len(df.columns))
        return results
