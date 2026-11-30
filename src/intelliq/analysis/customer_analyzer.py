from pathlib import Path

import pandas as pd


class CustomerAnalyzer:
    """
    Customer analytics module for INTELLIQ.

    Analyzes:
    - Customer counts
    - One-time vs repeat customers
    - Customer purchase frequency
    - Customer revenue
    - Average revenue per customer
    - Customer geographic distribution
    - Revenue by state
    - Top customers by revenue
    """

    def __init__(self, data_dir=None):
        if data_dir is None:
            project_root = Path(__file__).resolve().parents[3]
            data_dir = project_root / "data" / "olist"

        self.data_dir = Path(data_dir)

        self.customers = None
        self.orders = None
        self.order_items = None

        self.customer_data = None
        self.customer_summary = None
        self.state_analysis = None

    # ---------------------------------------------------------
    # DATA LOADING
    # ---------------------------------------------------------

    def load_data(self):
        customers_path = self.data_dir / "olist_customers_dataset.csv"
        orders_path = self.data_dir / "olist_orders_dataset.csv"
        order_items_path = self.data_dir / "olist_order_items_dataset.csv"

        self.customers = pd.read_csv(customers_path)
        self.orders = pd.read_csv(orders_path)
        self.order_items = pd.read_csv(order_items_path)

        print("Customer analysis datasets loaded successfully.")

    # ---------------------------------------------------------
    # DATA PREPARATION
    # ---------------------------------------------------------

    def prepare_data(self):
        if self.customers is None:
            self.load_data()

        # Aggregate order item revenue at order level.
        order_revenue = (
            self.order_items
            .groupby("order_id")
            .agg(
                order_revenue=("price", "sum"),
                order_freight=("freight_value", "sum"),
                items_purchased=("order_id", "count"),
            )
            .reset_index()
        )

        # Merge orders with customer information.
        customer_orders = self.orders.merge(
            self.customers,
            on="customer_id",
            how="left"
        )

        # Merge aggregated order-level revenue.
        customer_orders = customer_orders.merge(
            order_revenue,
            on="order_id",
            how="left"
        )

        # Convert order timestamps.
        customer_orders["order_purchase_timestamp"] = pd.to_datetime(
            customer_orders["order_purchase_timestamp"],
            errors="coerce"
        )

        # Missing order revenue is treated as zero.
        customer_orders["order_revenue"] = (
            customer_orders["order_revenue"].fillna(0)
        )

        customer_orders["order_freight"] = (
            customer_orders["order_freight"].fillna(0)
        )

        customer_orders["items_purchased"] = (
            customer_orders["items_purchased"].fillna(0)
        )

        self.customer_data = customer_orders

        print("Customer dataset prepared successfully.")

    # ---------------------------------------------------------
    # CUSTOMER-LEVEL ANALYSIS
    # ---------------------------------------------------------

    def analyze_customers(self):
        if self.customer_data is None:
            self.prepare_data()

        # Use customer_unique_id to identify individual customers.
        # customer_id represents a customer record associated with an order.
        # customer_unique_id is used to identify customers across purchases.

        customer_summary = (
            self.customer_data
            .groupby("customer_unique_id")
            .agg(
                total_orders=("order_id", "nunique"),
                total_revenue=("order_revenue", "sum"),
                total_freight=("order_freight", "sum"),
                total_items=("items_purchased", "sum"),
                first_purchase=("order_purchase_timestamp", "min"),
                last_purchase=("order_purchase_timestamp", "max"),
                customer_state=("customer_state", "first"),
                customer_city=("customer_city", "first"),
            )
            .reset_index()
        )

        customer_summary["customer_type"] = (
            customer_summary["total_orders"]
            .apply(
                lambda count: (
                    "Repeat Customer"
                    if count > 1
                    else "One-Time Customer"
                )
            )
        )

        customer_summary["average_order_value"] = (
            customer_summary["total_revenue"]
            / customer_summary["total_orders"].replace(0, pd.NA)
        )

        customer_summary["revenue_per_item"] = (
            customer_summary["total_revenue"]
            / customer_summary["total_items"].replace(0, pd.NA)
        )

        self.customer_summary = customer_summary

        return customer_summary

    # ---------------------------------------------------------
    # CUSTOMER KPI ANALYSIS
    # ---------------------------------------------------------

    def analyze_customer_kpis(self):
        if self.customer_summary is None:
            self.analyze_customers()

        total_customers = len(self.customer_summary)

        repeat_customers = (
            self.customer_summary["customer_type"]
            == "Repeat Customer"
        ).sum()

        one_time_customers = (
            self.customer_summary["customer_type"]
            == "One-Time Customer"
        ).sum()

        total_orders = self.customer_summary["total_orders"].sum()

        total_revenue = self.customer_summary["total_revenue"].sum()

        total_items = self.customer_summary["total_items"].sum()

        average_orders_per_customer = (
            total_orders / total_customers
            if total_customers > 0
            else 0
        )

        average_revenue_per_customer = (
            total_revenue / total_customers
            if total_customers > 0
            else 0
        )

        repeat_customer_rate = (
            repeat_customers / total_customers * 100
            if total_customers > 0
            else 0
        )

        one_time_customer_rate = (
            one_time_customers / total_customers * 100
            if total_customers > 0
            else 0
        )

        average_order_value = (
            total_revenue / total_orders
            if total_orders > 0
            else 0
        )

        return {
            "total_customers": total_customers,
            "repeat_customers": repeat_customers,
            "one_time_customers": one_time_customers,
            "repeat_customer_rate": repeat_customer_rate,
            "one_time_customer_rate": one_time_customer_rate,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "total_items": total_items,
            "average_orders_per_customer": average_orders_per_customer,
            "average_revenue_per_customer": average_revenue_per_customer,
            "average_order_value": average_order_value,
        }

    # ---------------------------------------------------------
    # CUSTOMER TYPE ANALYSIS
    # ---------------------------------------------------------

    def analyze_customer_types(self):
        if self.customer_summary is None:
            self.analyze_customers()

        customer_type_analysis = (
            self.customer_summary
            .groupby("customer_type")
            .agg(
                customers=("customer_unique_id", "count"),
                total_orders=("total_orders", "sum"),
                total_revenue=("total_revenue", "sum"),
                average_revenue_per_customer=("total_revenue", "mean"),
                average_orders_per_customer=("total_orders", "mean"),
            )
            .reset_index()
        )

        customer_type_analysis["customer_share_pct"] = (
            customer_type_analysis["customers"]
            / customer_type_analysis["customers"].sum()
            * 100
        )

        customer_type_analysis["revenue_share_pct"] = (
            customer_type_analysis["total_revenue"]
            / customer_type_analysis["total_revenue"].sum()
            * 100
        )

        return customer_type_analysis

    # ---------------------------------------------------------
    # GEOGRAPHICAL ANALYSIS
    # ---------------------------------------------------------

    def analyze_customer_geography(self):
        if self.customer_summary is None:
            self.analyze_customers()

        state_analysis = (
            self.customer_summary
            .groupby("customer_state")
            .agg(
                customers=("customer_unique_id", "count"),
                total_orders=("total_orders", "sum"),
                total_revenue=("total_revenue", "sum"),
                average_revenue_per_customer=("total_revenue", "mean"),
            )
            .reset_index()
        )

        state_analysis["customer_share_pct"] = (
            state_analysis["customers"]
            / state_analysis["customers"].sum()
            * 100
        )

        state_analysis["revenue_share_pct"] = (
            state_analysis["total_revenue"]
            / state_analysis["total_revenue"].sum()
            * 100
        )

        state_analysis = state_analysis.sort_values(
            by="total_revenue",
            ascending=False
        )

        self.state_analysis = state_analysis

        return state_analysis

    # ---------------------------------------------------------
    # TOP CUSTOMERS
    # ---------------------------------------------------------

    def top_customers_by_revenue(self, n=10):
        if self.customer_summary is None:
            self.analyze_customers()

        return (
            self.customer_summary
            .sort_values(
                by="total_revenue",
                ascending=False
            )
            .head(n)
        )

    # ---------------------------------------------------------
    # CUSTOMER ORDER FREQUENCY
    # ---------------------------------------------------------

    def analyze_order_frequency(self):
        if self.customer_summary is None:
            self.analyze_customers()

        frequency_analysis = (
            self.customer_summary
            .groupby("total_orders")
            .agg(
                customers=("customer_unique_id", "count"),
                total_revenue=("total_revenue", "sum"),
            )
            .reset_index()
            .sort_values("total_orders")
        )

        frequency_analysis["customer_share_pct"] = (
            frequency_analysis["customers"]
            / frequency_analysis["customers"].sum()
            * 100
        )

        return frequency_analysis

    # ---------------------------------------------------------
    # CUSTOMER REVENUE CONCENTRATION
    # ---------------------------------------------------------

    def analyze_revenue_concentration(self):
        if self.customer_summary is None:
            self.analyze_customers()

        ranked_customers = (
            self.customer_summary
            .sort_values(
                "total_revenue",
                ascending=False
            )
            .reset_index(drop=True)
        )

        total_revenue = ranked_customers["total_revenue"].sum()

        ranked_customers["revenue_share_pct"] = (
            ranked_customers["total_revenue"]
            / total_revenue
            * 100
        )

        ranked_customers["cumulative_revenue_share_pct"] = (
            ranked_customers["revenue_share_pct"].cumsum()
        )

        top_1_pct_count = max(
            1,
            int(len(ranked_customers) * 0.01)
        )

        top_5_pct_count = max(
            1,
            int(len(ranked_customers) * 0.05)
        )

        top_10_pct_count = max(
            1,
            int(len(ranked_customers) * 0.10)
        )

        top_1_pct_revenue_share = (
            ranked_customers.head(top_1_pct_count)["total_revenue"].sum()
            / total_revenue
            * 100
            if total_revenue > 0
            else 0
        )

        top_5_pct_revenue_share = (
            ranked_customers.head(top_5_pct_count)["total_revenue"].sum()
            / total_revenue
            * 100
            if total_revenue > 0
            else 0
        )

        top_10_pct_revenue_share = (
            ranked_customers.head(top_10_pct_count)["total_revenue"].sum()
            / total_revenue
            * 100
            if total_revenue > 0
            else 0
        )

        return {
            "ranked_customers": ranked_customers,
            "top_1_pct_revenue_share": top_1_pct_revenue_share,
            "top_5_pct_revenue_share": top_5_pct_revenue_share,
            "top_10_pct_revenue_share": top_10_pct_revenue_share,
        }

    # ---------------------------------------------------------
    # REPORT GENERATION
    # ---------------------------------------------------------

    def generate_report(self):
        if self.customer_summary is None:
            self.analyze_customers()

        kpis = self.analyze_customer_kpis()
        customer_types = self.analyze_customer_types()
        geography = self.analyze_customer_geography()
        order_frequency = self.analyze_order_frequency()
        concentration = self.analyze_revenue_concentration()

        print("\n" + "=" * 60)
        print("INTELLIQ | CUSTOMER ANALYSIS")
        print("=" * 60)

        print("\nCUSTOMER KPIs")
        print("-" * 60)

        print(f"Total Customers: {kpis['total_customers']:,}")
        print(f"Repeat Customers: {kpis['repeat_customers']:,}")
        print(f"One-Time Customers: {kpis['one_time_customers']:,}")

        print(
            f"Repeat Customer Rate: "
            f"{kpis['repeat_customer_rate']:.2f}%"
        )

        print(
            f"One-Time Customer Rate: "
            f"{kpis['one_time_customer_rate']:.2f}%"
        )

        print(
            f"Average Orders per Customer: "
            f"{kpis['average_orders_per_customer']:.2f}"
        )

        print(
            f"Average Revenue per Customer: "
            f"R$ {kpis['average_revenue_per_customer']:,.2f}"
        )

        print(
            f"Average Order Value: "
            f"R$ {kpis['average_order_value']:,.2f}"
        )

        print(
            f"Total Customer Revenue: "
            f"R$ {kpis['total_revenue']:,.2f}"
        )

        print("\nCUSTOMER TYPE ANALYSIS")
        print("-" * 60)

        print(
            customer_types.to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "average_revenue_per_customer": "{:,.2f}".format,
                    "average_orders_per_customer": "{:.2f}".format,
                    "customer_share_pct": "{:.2f}%".format,
                    "revenue_share_pct": "{:.2f}%".format,
                }
            )
        )

        print("\nTOP 10 CUSTOMER STATES BY REVENUE")
        print("-" * 60)

        print(
            geography.head(10).to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "average_revenue_per_customer": "{:,.2f}".format,
                    "customer_share_pct": "{:.2f}%".format,
                    "revenue_share_pct": "{:.2f}%".format,
                }
            )
        )

        print("\nCUSTOMER ORDER FREQUENCY")
        print("-" * 60)

        print(
            order_frequency.to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "customer_share_pct": "{:.2f}%".format,
                }
            )
        )

        print("\nTOP 10 CUSTOMERS BY REVENUE")
        print("-" * 60)

        print(
            self.top_customers_by_revenue(10).to_string(
                index=False,
                formatters={
                    "total_revenue": "{:,.2f}".format,
                    "total_freight": "{:,.2f}".format,
                    "average_order_value": "{:,.2f}".format,
                    "revenue_per_item": "{:,.2f}".format,
                }
            )
        )

        print("\nCUSTOMER REVENUE CONCENTRATION")
        print("-" * 60)

        print(
            f"Top 1% Customer Revenue Share: "
            f"{concentration['top_1_pct_revenue_share']:.2f}%"
        )

        print(
            f"Top 5% Customer Revenue Share: "
            f"{concentration['top_5_pct_revenue_share']:.2f}%"
        )

        print(
            f"Top 10% Customer Revenue Share: "
            f"{concentration['top_10_pct_revenue_share']:.2f}%"
        )

        print("\nCustomer analysis completed successfully.")

    # ---------------------------------------------------------
    # EXECUTION
    # ---------------------------------------------------------


if __name__ == "__main__":
    analyzer = CustomerAnalyzer()
    analyzer.generate_report()