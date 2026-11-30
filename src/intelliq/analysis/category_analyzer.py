
from pathlib import Path
import pandas as pd


class CategoryAnalyzer:

    def __init__(self, data_dir=None):

        if data_dir is None:
            project_root = Path(__file__).resolve().parents[3]
            data_dir = project_root / "data" / "olist"

        self.data_dir = Path(data_dir)

        self.order_items = None
        self.products = None
        self.category_translation = None
        self.category_data = None

    # =========================================================
    # LOAD DATA
    # =========================================================

    def load_data(self):

        self.order_items = pd.read_csv(
            self.data_dir / "olist_order_items_dataset.csv"
        )

        self.products = pd.read_csv(
            self.data_dir / "olist_products_dataset.csv"
        )

        self.category_translation = pd.read_csv(
            self.data_dir / "product_category_name_translation.csv"
        )

        print("Category analysis datasets loaded successfully.")

    # =========================================================
    # PREPARE CATEGORY DATA
    # =========================================================

    def prepare_data(self):

        if (
            self.order_items is None
            or self.products is None
            or self.category_translation is None
        ):
            self.load_data()

        # Join order items with product information
        category_data = self.order_items.merge(
            self.products,
            on="product_id",
            how="left"
        )

        # Join English category translations
        category_data = category_data.merge(
            self.category_translation,
            on="product_category_name",
            how="left"
        )

        # Replace missing categories with a clear label
        category_data["product_category_name_english"] = (
            category_data["product_category_name_english"]
            .fillna("Unknown Category")
        )

        # Standardize category labels
        category_data["product_category_name_english"] = (
            category_data["product_category_name_english"]
            .str.strip()
            .str.title()
        )

        self.category_data = category_data

        print("Category dataset prepared successfully.")

        return category_data

    # =========================================================
    # CATEGORY PERFORMANCE
    # =========================================================

    def analyze_category_performance(self):

        if self.category_data is None:
            self.prepare_data()

        category_performance = (
            self.category_data
            .groupby("product_category_name_english")
            .agg(
                total_revenue=("price", "sum"),
                total_freight=("freight_value", "sum"),
                items_sold=("order_id", "count"),
                total_orders=("order_id", "nunique"),
                unique_products=("product_id", "nunique"),
                unique_sellers=("seller_id", "nunique"),
                average_item_price=("price", "mean")
            )
            .reset_index()
        )

        # Revenue per order for each category
        category_performance["revenue_per_order"] = (
            category_performance["total_revenue"]
            / category_performance["total_orders"]
        )

        # Freight as a percentage of category revenue
        category_performance["freight_to_sales_pct"] = (
            category_performance["total_freight"]
            / category_performance["total_revenue"]
            * 100
        )

        # Contribution to total revenue
        total_revenue = category_performance["total_revenue"].sum()

        category_performance["revenue_share_pct"] = (
            category_performance["total_revenue"]
            / total_revenue
            * 100
        )

        # Sort by revenue
        category_performance = category_performance.sort_values(
            by="total_revenue",
            ascending=False
        )

        # Calculate cumulative revenue contribution
        category_performance["cumulative_revenue_share_pct"] = (
            category_performance["revenue_share_pct"].cumsum()
        )

        self.category_performance = category_performance

        return category_performance

    # =========================================================
    # TOP CATEGORIES BY REVENUE
    # =========================================================

    def top_categories_by_revenue(self, n=10):

        category_performance = self.analyze_category_performance()

        return category_performance.nlargest(
            n,
            "total_revenue"
        )

    # =========================================================
    # TOP CATEGORIES BY VOLUME
    # =========================================================

    def top_categories_by_volume(self, n=10):

        category_performance = self.analyze_category_performance()

        return category_performance.nlargest(
            n,
            "items_sold"
        )

    # =========================================================
    # TOP CATEGORIES BY AVERAGE PRICE
    # =========================================================

    def top_categories_by_average_price(self, n=10):

        category_performance = self.analyze_category_performance()

        return category_performance.nlargest(
            n,
            "average_item_price"
        )

    # =========================================================
    # CATEGORY CONCENTRATION
    # =========================================================

    def analyze_category_concentration(self):

        category_performance = self.analyze_category_performance()

        total_categories = len(category_performance)

        top_5_share = (
            category_performance.head(5)["revenue_share_pct"].sum()
        )

        top_10_share = (
            category_performance.head(10)["revenue_share_pct"].sum()
        )

        categories_for_80_percent = (
            category_performance[
                category_performance[
                    "cumulative_revenue_share_pct"
                ] <= 80
            ].shape[0] + 1
        )

        print("\n" + "=" * 60)
        print("INTELLIQ | CATEGORY REVENUE CONCENTRATION")
        print("=" * 60)

        print(f"Total Categories: {total_categories}")
        print(f"Top 5 Revenue Share: {top_5_share:.2f}%")
        print(f"Top 10 Revenue Share: {top_10_share:.2f}%")
        print(
            f"Categories required to reach approximately 80% revenue: "
            f"{categories_for_80_percent}"
        )

        return {
            "total_categories": total_categories,
            "top_5_revenue_share_pct": top_5_share,
            "top_10_revenue_share_pct": top_10_share,
            "categories_for_80_percent": categories_for_80_percent
        }

    # =========================================================
    # REPORT
    # =========================================================

    def generate_report(self):

        category_performance = self.analyze_category_performance()

        # -----------------------------------------------------
        # Overall summary
        # -----------------------------------------------------

        total_revenue = category_performance["total_revenue"].sum()

        total_items = category_performance["items_sold"].sum()

        total_orders = self.category_data["order_id"].nunique()

        total_categories = len(category_performance)

        print("\n" + "=" * 60)
        print("INTELLIQ | PRODUCT & CATEGORY ANALYSIS")
        print("=" * 60)

        print(f"Total Category Revenue: {total_revenue:,.2f}")
        print(f"Total Items Sold: {total_items:,}")
        print(f"Total Orders: {total_orders:,}")
        print(f"Product Categories: {total_categories:,}")

        # -----------------------------------------------------
        # Top categories by revenue
        # -----------------------------------------------------

        print("\n" + "=" * 60)
        print("TOP 10 CATEGORIES BY REVENUE")
        print("=" * 60)

        top_revenue = self.top_categories_by_revenue(10)

        print(
            top_revenue[
                [
                    "product_category_name_english",
                    "total_revenue",
                    "items_sold",
                    "total_orders",
                    "revenue_share_pct"
                ]
            ].to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "revenue_share_pct": "{:.2f}%".format
                }
            )
        )

        # -----------------------------------------------------
        # Top categories by volume
        # -----------------------------------------------------

        print("\n" + "=" * 60)
        print("TOP 10 CATEGORIES BY ITEM VOLUME")
        print("=" * 60)

        top_volume = self.top_categories_by_volume(10)

        print(
            top_volume[
                [
                    "product_category_name_english",
                    "items_sold",
                    "total_revenue",
                    "average_item_price"
                ]
            ].to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "average_item_price": "{:,.2f}".format
                }
            )
        )

        # -----------------------------------------------------
        # Top categories by average price
        # -----------------------------------------------------

        print("\n" + "=" * 60)
        print("TOP 10 CATEGORIES BY AVERAGE ITEM PRICE")
        print("=" * 60)

        top_average_price = (
            self.top_categories_by_average_price(10)
        )

        print(
            top_average_price[
                [
                    "product_category_name_english",
                    "average_item_price",
                    "total_revenue",
                    "items_sold"
                ]
            ].to_string(
                index=False,
                formatters={
                    "average_item_price": "{:,.2f}".format,
                    "total_revenue": "{:,.2f}".format
                }
            )
        )

        # -----------------------------------------------------
        # Freight analysis
        # -----------------------------------------------------

        print("\n" + "=" * 60)
        print("TOP 10 CATEGORIES BY FREIGHT-TO-SALES RATIO")
        print("=" * 60)

        top_freight = category_performance.nlargest(
            10,
            "freight_to_sales_pct"
        )

        print(
            top_freight[
                [
                    "product_category_name_english",
                    "total_revenue",
                    "total_freight",
                    "freight_to_sales_pct"
                ]
            ].to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "total_freight": "{:,.2f}".format,
                    "freight_to_sales_pct": "{:.2f}%".format
                }
            )
        )

        # -----------------------------------------------------
        # Concentration analysis
        # -----------------------------------------------------

        self.analyze_category_concentration()

        print("\nCategory analysis completed successfully.")

        return category_performance


# =============================================================
# STANDALONE EXECUTION
# =============================================================

if __name__ == "__main__":

    analyzer = CategoryAnalyzer()

    analyzer.generate_report()
