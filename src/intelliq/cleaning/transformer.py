import pandas as pd


class DataTransformer:
    """Transform cleaned datasets into analysis-ready data."""

    def convert_data_types(
        self,
        df: pd.DataFrame,
        type_mapping: dict
    ) -> pd.DataFrame:
        """Convert columns to specified data types."""

        df = df.copy()

        for column, dtype in type_mapping.items():
            if column in df.columns:
                df[column] = df[column].astype(dtype)

        return df

    def standardize_categories(
        self,
        df: pd.DataFrame,
        column: str
    ) -> pd.DataFrame:
        """Standardize categorical text values."""

        df = df.copy()

        if column in df.columns:
            df[column] = (
                df[column]
                .astype("string")
                .str.strip()
                .str.title()
            )

        return df

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run the transformation pipeline."""

        df = df.copy()

        return df