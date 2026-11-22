import pandas as pd


class DataValidator:
    """
    Basic data quality validation engine for INTELLIQ.
    """

    def validate(self, df: pd.DataFrame) -> dict:
        """
        Run basic validation checks on a DataFrame.
        """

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

        # Check whether dataset is empty
        if df.empty:
            results["validation_passed"] = False

        # Check whether missing values exist
        if df.isnull().any().any():
            results["validation_passed"] = False

        # Check whether duplicate rows exist
        if df.duplicated().any():
            results["validation_passed"] = False

        return results