import pandas as pd
from intelliq.logging import setup_logger


class DataTransformer:
    """Apply explicit, opt-in type conversions and category standardization."""
    def __init__(self):
        self.logger = setup_logger()

    def convert_data_types(self, df, type_mapping):
        df = df.copy()
        for column, dtype in type_mapping.items():
            if column in df.columns:
                try:
                    df[column] = df[column].astype(dtype)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Could not convert column '{column}' to {dtype}: {exc}") from exc
        return df

    def standardize_categories(self, df, column):
        df = df.copy()
        if column in df.columns:
            df[column] = df[column].astype("string").str.strip().str.title()
        return df
    def transform(self, df):
        if not isinstance(df, pd.DataFrame):
            raise TypeError("Input must be a pandas DataFrame.")
        self.logger.info("Transformation stage | Rows: %d | Columns: %d", len(df), len(df.columns))
        return df.copy()
