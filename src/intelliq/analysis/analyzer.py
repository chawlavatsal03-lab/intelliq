import pandas as pd


class Analyzer:
    """Analyze datasets and generate business insights."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()

    # -------------------------
    # Overall Revenue Analysis
    # -------------------------

    def total_revenue(self) -> float:
        """Calculate total revenue across all companies."""
        return self.df["revenue"].sum()

    def average_revenue(self) -> float:
        """Calculate average revenue across all companies."""
        return self.df["revenue"].mean()

    def median_revenue(self) -> float:
        """Calculate median revenue across all companies."""
        return self.df["revenue"].median()

    # -------------------------
    # Company-Level Analysis
    # -------------------------

    def highest_revenue_company(self) -> dict:
        """Return the company with the highest revenue."""
        company = self.df.loc[self.df["revenue"].idxmax()]

        return {
            "company": company["company"],
            "revenue": company["revenue"]
        }

    def lowest_revenue_company(self) -> dict:
        """Return the company with the lowest revenue."""
        company = self.df.loc[self.df["revenue"].idxmin()]

        return {
            "company": company["company"],
            "revenue": company["revenue"]
        }

    def revenue_ranking(self) -> pd.DataFrame:
        """Rank companies by revenue from highest to lowest."""
        return self.df.sort_values(
            by="revenue",
            ascending=False
        ).reset_index(drop=True)

    # -------------------------
    # Sector-Level Analysis
    # -------------------------

    def revenue_by_sector(self) -> pd.DataFrame:
        """Calculate total revenue for each sector."""
        return (
            self.df.groupby("sector")["revenue"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )

    def average_revenue_by_sector(self) -> pd.DataFrame:
        """Calculate average company revenue for each sector."""
        return (
            self.df.groupby("sector")["revenue"]
            .mean()
            .sort_values(ascending=False)
            .reset_index()
        )

    def companies_by_sector(self) -> pd.DataFrame:
        """Count the number of companies in each sector."""
        return (
            self.df.groupby("sector")["company"]
            .count()
            .sort_values(ascending=False)
            .reset_index(name="company_count")
        )