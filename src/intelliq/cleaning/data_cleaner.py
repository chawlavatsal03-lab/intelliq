import pandas as pd
from intelliq.logging import setup_logger


class DataCleaner:
    """Clean column labels, whitespace, empty strings, and duplicate rows."""
    def __init__(self):
        self.logger = setup_logger()

    def clean_column_names(self, df):
        df = df.copy()
        df.columns = df.columns.astype(str).str.strip().str.lower().str.replace(r"\s+", "_", regex=True)
        return df

    def clean_whitespace(self, df):
        df = df.copy()
        for column in df.select_dtypes(include=["object", "string"]).columns:
            df[column] = df[column].map(lambda value: value.strip() if isinstance(value, str) else value)
        return df
    def remove_empty_strings(self, df):
        df = df.copy()
        return df.replace(r"^\s*$", pd.NA, regex=True)
    def remove_duplicates(self, df):
        return df.drop_duplicates().reset_index(drop=True)
    def clean(self, df):
        if not isinstance(df, pd.DataFrame):
            raise TypeError("Input must be a pandas DataFrame.")
        self.logger.info("Cleaning started | Rows: %d | Columns: %d", len(df), len(df.columns))
        cleaned = self.clean_column_names(df)
        cleaned = self.clean_whitespace(cleaned)
        cleaned = self.remove_empty_strings(cleaned)
        cleaned = self.remove_duplicates(cleaned)
        self.logger.info("Cleaning completed | Rows before: %d | Rows after: %d", len(df), len(cleaned))
        return cleaned
