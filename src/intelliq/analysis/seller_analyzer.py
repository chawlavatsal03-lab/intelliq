from pathlib import Path

import pandas as pd


class SellerAnalyzer:
    """
    Seller analytics module for INTELLIQ.

    Analyzes:
    - Seller revenue
    - Seller order volume
    - Items sold
    - Average item price
    - Revenue per order
    - Freight contribution
    - Seller geographic distribution
    - Marketplace revenue concentration
    """

    def __init__(self, data_dir=None):
        if data_dir is None:
            project_root = Path(__file__).resolve().parents[3]
            data_dir = project_root / "data" / "olist"

        self.data_dir = Path(data_dir)

        self.sellers = None
        self.order_items = None
        self.orders = None

        self.seller_data = None
        self.seller_summary = None
        self.state_analysis = None

    # ---------------------------------------------------------
    # DATA LOADING
    # ---------------------------------------------------------

    def load_data(self):
        self.sellers = pd.read_csv(
            self.data_dir / "olist_sellers_dataset.csv"
        )

        self.order_items = pd.read_csv(
            self.data_dir / "olist_order_items_dataset.csv"
        )

        self.orders = pd.read_csv(
            self.data_dir / "olist_orders_dataset.csv"
        )

        print("Seller analysis datasets loaded successfully.")

    # ---------------------------------------------------------
    # DATA PREPARATION
    # ---------------------------------------------------------

    def prepare_data(self):
        if self.sellers is None:
            self.load_data()

        # Join order items to order information.
        seller_orders = self.order_items.merge(
            self.orders,
            on="order_id",
            how="left"
        )

        # Join seller information.
        seller_orders = seller_orders.merge(
            self.sellers,
            on="seller_id",
            how="left"
        )

        # Convert timestamps.
        seller_orders["order_purchase_timestamp"] = pd.to_datetime(
            seller_orders["order_purchase_timestamp"],
            errors="coerce"
        )

        seller_orders["price"] = pd.to_numeric(
            seller_orders["price"],
            errors="coerce"
        ).fillna(0)

        seller_orders["freight_value"] = pd.to_numeric(
            seller_orders["freight_value"],
            errors="coerce"
        ).fillna(0)

        self.seller_data = seller_orders

        print("Seller dataset prepared successfully.")

    # ---------------------------------------------------------
    # SELLER PERFORMANCE
    # ---------------------------------------------------------

    def analyze_sellers(self):
        if self.seller_data is None:
            self.prepare_data()

        seller_summary = (
            self.seller_data
            .groupby("seller_id")
            .agg(
                items_sold=("order_id", "count"),
                total_orders=("order_id", "nunique"),
                total_revenue=("price", "sum"),
                total_freight=("freight_value", "sum"),
                average_item_price=("price", "mean"),
                seller_state=("seller_state", "first"),
                seller_city=("seller_city", "first"),
            )
            .reset_index()
        )

        seller_summary["revenue_per_order"] = (
            seller_summary["total_revenue"]
            / seller_summary["total_orders"].replace(0, pd.NA)
        )

        seller_summary["freight_to_sales_pct"] = (
            seller_summary["total_freight"]
            / seller_summary["total_revenue"].replace(0, pd.NA)
            * 100
        )

        seller_summary["revenue_share_pct"] = (
            seller_summary["total_revenue"]
            / seller_summary["total_revenue"].sum()
            * 100
        )

        seller_summary = seller_summary.sort_values(
            "total_revenue",
            ascending=False
        ).reset_index(drop=True)

        seller_summary["cumulative_revenue_share_pct"] = (
            seller_summary["revenue_share_pct"].cumsum()
        )

        self.seller_summary = seller_summary

        return seller_summary

    # ---------------------------------------------------------
    # SELLER KPIs
    # ---------------------------------------------------------

    def analyze_seller_kpis(self):
        if self.seller_summary is None:
            self.analyze_sellers()

        total_sellers = len(self.seller_summary)

        active_sellers = (
            self.seller_summary["total_orders"] > 0
        ).sum()

        total_orders = self.seller_summary["total_orders"].sum()

        total_items = self.seller_summary["items_sold"].sum()

        total_revenue = self.seller_summary["total_revenue"].sum()

        total_freight = self.seller_summary["total_freight"].sum()

        average_revenue_per_seller = (
            total_revenue / active_sellers
            if active_sellers > 0
            else 0
        )

        average_orders_per_seller = (
            total_orders / active_sellers
            if active_sellers > 0
            else 0
        )

        average_item_price = (
            total_revenue / total_items
            if total_items > 0
            else 0
        )

        average_revenue_per_order = (
            total_revenue / total_orders
            if total_orders > 0
            else 0
        )

        freight_to_sales_pct = (
            total_freight / total_revenue * 100
            if total_revenue > 0
            else 0
        )

        return {
            "total_sellers": total_sellers,
            "active_sellers": active_sellers,
            "total_orders": total_orders,
            "total_items": total_items,
            "total_revenue": total_revenue,
            "total_freight": total_freight,
            "average_revenue_per_seller": average_revenue_per_seller,
            "average_orders_per_seller": average_orders_per_seller,
            "average_item_price": average_item_price,
            "average_revenue_per_order": average_revenue_per_order,
            "freight_to_sales_pct": freight_to_sales_pct,
        }

    # ---------------------------------------------------------
    # TOP SELLERS
    # ---------------------------------------------------------

    def top_sellers_by_revenue(self, n=10):
        if self.seller_summary is None:
            self.analyze_sellers()

        return (
            self.seller_summary
            .sort_values("total_revenue", ascending=False)
            .head(n)
        )

    def top_sellers_by_volume(self, n=10):
        if self.seller_summary is None:
            self.analyze_sellers()

        return (
            self.seller_summary
            .sort_values("items_sold", ascending=False)
            .head(n)
        )

    def top_sellers_by_orders(self, n=10):
        if self.seller_summary is None:
            self.analyze_sellers()

        return (
            self.seller_summary
            .sort_values("total_orders", ascending=False)
            .head(n)
        )

    # ---------------------------------------------------------
    # SELLER GEOGRAPHY
    # ---------------------------------------------------------

    def analyze_seller_geography(self):
        if self.seller_summary is None:
            self.analyze_sellers()

        state_analysis = (
            self.seller_summary
            .groupby("seller_state")
            .agg(
                sellers=("seller_id", "count"),
                total_orders=("total_orders", "sum"),
                total_items=("items_sold", "sum"),
                total_revenue=("total_revenue", "sum"),
                average_revenue_per_seller=("total_revenue", "mean"),
            )
            .reset_index()
        )

        state_analysis["seller_share_pct"] = (
            state_analysis["sellers"]
            / state_analysis["sellers"].sum()
            * 100
        )

        state_analysis["revenue_share_pct"] = (
            state_analysis["total_revenue"]
            / state_analysis["total_revenue"].sum()
            * 100
        )

        state_analysis = state_analysis.sort_values(
            "total_revenue",
            ascending=False
        )

        self.state_analysis = state_analysis

        return state_analysis

    # ---------------------------------------------------------
    # SELLER REVENUE CONCENTRATION
    # ---------------------------------------------------------

    def analyze_revenue_concentration(self):
        if self.seller_summary is None:
            self.analyze_sellers()

        ranked_sellers = (
            self.seller_summary
            .sort_values("total_revenue", ascending=False)
            .reset_index(drop=True)
        )

        total_revenue = ranked_sellers["total_revenue"].sum()
        seller_count = len(ranked_sellers)

        ranked_sellers["revenue_share_pct"] = (
            ranked_sellers["total_revenue"]
            / total_revenue
            * 100
        )

        ranked_sellers["cumulative_revenue_share_pct"] = (
            ranked_sellers["revenue_share_pct"].cumsum()
        )

        top_1_pct_count = max(
            1,
            int(seller_count * 0.01)
        )

        top_5_pct_count = max(
            1,
            int(seller_count * 0.05)
        )

        top_10_pct_count = max(
            1,
            int(seller_count * 0.10)
        )

        top_1_pct_share = (
            ranked_sellers.head(top_1_pct_count)["total_revenue"].sum()
            / total_revenue
            * 100
            if total_revenue > 0
            else 0
        )

        top_5_pct_share = (
            ranked_sellers.head(top_5_pct_count)["total_revenue"].sum()
            / total_revenue
            * 100
            if total_revenue > 0
            else 0
        )

        top_10_pct_share = (
            ranked_sellers.head(top_10_pct_count)["total_revenue"].sum()
            / total_revenue
            * 100
            if total_revenue > 0
            else 0
        )

        return {
            "ranked_sellers": ranked_sellers,
            "top_1_pct_revenue_share": top_1_pct_share,
            "top_5_pct_revenue_share": top_5_pct_share,
            "top_10_pct_revenue_share": top_10_pct_share,
        }

    # ---------------------------------------------------------
    # SELLER ORDER DISTRIBUTION
    # ---------------------------------------------------------

    def analyze_seller_order_distribution(self):
        if self.seller_summary is None:
            self.analyze_sellers()

        distribution = (
            self.seller_summary
            .groupby("total_orders")
            .agg(
                sellers=("seller_id", "count"),
                total_revenue=("total_revenue", "sum"),
            )
            .reset_index()
            .sort_values("total_orders")
        )

        distribution["seller_share_pct"] = (
            distribution["sellers"]
            / distribution["sellers"].sum()
            * 100
        )

        return distribution

    # ---------------------------------------------------------
    # REPORT GENERATION
    # ---------------------------------------------------------

    def generate_report(self):
        if self.seller_summary is None:
            self.analyze_sellers()

        kpis = self.analyze_seller_kpis()
        geography = self.analyze_seller_geography()
        concentration = self.analyze_revenue_concentration()
        distribution = self.analyze_seller_order_distribution()

        print("\n" + "=" * 60)
        print("INTELLIQ | SELLER ANALYSIS")
        print("=" * 60)

        print("\nSELLER KPIs")
        print("-" * 60)

        print(f"Total Sellers: {kpis['total_sellers']:,}")
        print(f"Active Sellers: {kpis['active_sellers']:,}")
        print(f"Total Orders: {kpis['total_orders']:,}")
        print(f"Items Sold: {kpis['total_items']:,}")

        print(
            f"Total Seller Revenue: "
            f"R$ {kpis['total_revenue']:,.2f}"
        )

        print(
            f"Total Freight: "
            f"R$ {kpis['total_freight']:,.2f}"
        )

        print(
            f"Average Revenue per Seller: "
            f"R$ {kpis['average_revenue_per_seller']:,.2f}"
        )

        print(
            f"Average Orders per Seller: "
            f"{kpis['average_orders_per_seller']:.2f}"
        )

        print(
            f"Average Item Price: "
            f"R$ {kpis['average_item_price']:,.2f}"
        )

        print(
            f"Average Revenue per Order: "
            f"R$ {kpis['average_revenue_per_order']:,.2f}"
        )

        print(
            f"Freight-to-Sales Ratio: "
            f"{kpis['freight_to_sales_pct']:.2f}%"
        )

        print("\nTOP 10 SELLERS BY REVENUE")
        print("-" * 60)

        print(
            self.top_sellers_by_revenue(10).to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "total_freight": "{:,.2f}".format,
                    "average_item_price": "{:,.2f}".format,
                    "revenue_per_order": "{:,.2f}".format,
                    "revenue_share_pct": "{:.2f}%".format,
                }
            )
        )

        print("\nTOP 10 SELLERS BY ITEM VOLUME")
        print("-" * 60)

        print(
            self.top_sellers_by_volume(10).to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "average_item_price": "{:,.2f}".format,
                }
            )
        )

        print("\nTOP 10 SELLER STATES BY REVENUE")
        print("-" * 60)

        print(
            geography.head(10).to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "average_revenue_per_seller": "{:,.2f}".format,
                    "seller_share_pct": "{:.2f}%".format,
                    "revenue_share_pct": "{:.2f}%".format,
                }
            )
        )

        print("\nSELLER ORDER DISTRIBUTION")
        print("-" * 60)

        print(
            distribution.to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "seller_share_pct": "{:.2f}%".format,
                }
            )
        )

        print("\nSELLER REVENUE CONCENTRATION")
        print("-" * 60)

        print(
            f"Top 1% Seller Revenue Share: "
            f"{concentration['top_1_pct_revenue_share']:.2f}%"
        )

        print(
            f"Top 5% Seller Revenue Share: "
            f"{concentration['top_5_pct_revenue_share']:.2f}%"
        )

        print(
            f"Top 10% Seller Revenue Share: "
            f"{concentration['top_10_pct_revenue_share']:.2f}%"
        )

        print("\nSeller analysis completed successfully.")


if __name__ == "__main__":
    analyzer = SellerAnalyzer()
    analyzer.generate_report()