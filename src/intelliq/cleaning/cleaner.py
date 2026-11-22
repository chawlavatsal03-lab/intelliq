import pandas as pd


class DataCleaner:
    """Clean and standardize datasets."""

    def clean_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize column names."""

        df = df.copy()

        df.columns = (
            df.columns
            .str.strip()
            .str.lower()
            .str.replace(" ", "_")
        )

        return df

    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate rows."""

        return df.drop_duplicates().reset_index(drop=True)

    def clean_whitespace(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove leading and trailing whitespace from text columns."""

        df = df.copy()

        for column in df.select_dtypes(include="object").columns:
            df[column] = df[column].str.strip()

        return df

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run the complete cleaning pipeline."""

        df = self.clean_column_names(df)
        df = self.clean_whitespace(df)
        df = self.remove_duplicates(df)

        return df