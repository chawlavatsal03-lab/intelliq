from pathlib import Path

import pandas as pd


class DeliveryAnalyzer:
    """
    Delivery and logistics analytics module for INTELLIQ.

    Analyzes:
    - Actual delivery time
    - Estimated delivery time
    - Delivery delays
    - On-time delivery rate
    - Late delivery rate
    - Freight expenditure
    - Delivery performance by state
    - Monthly delivery trends
    - Longest delivery delays
    - Timestamp integrity anomalies
    """

    def __init__(self, data_dir=None):
        if data_dir is None:
            project_root = Path(__file__).resolve().parents[3]
            data_dir = project_root / "data" / "olist"

        self.data_dir = Path(data_dir)

        self.orders = None
        self.order_items = None
        self.customers = None

        self.delivery_data = None
        self.delivered_data = None
        self.state_analysis = None
        self.monthly_analysis = None

    # ---------------------------------------------------------
    # DATA LOADING
    # ---------------------------------------------------------

    def load_data(self):
        self.orders = pd.read_csv(
            self.data_dir / "olist_orders_dataset.csv"
        )

        self.order_items = pd.read_csv(
            self.data_dir / "olist_order_items_dataset.csv"
        )

        self.customers = pd.read_csv(
            self.data_dir / "olist_customers_dataset.csv"
        )

        print("Delivery analysis datasets loaded successfully.")

    # ---------------------------------------------------------
    # DATA PREPARATION
    # ---------------------------------------------------------

    def prepare_data(self):
        if self.orders is None:
            self.load_data()

        # Aggregate item-level data at order level.
        order_item_summary = (
            self.order_items
            .groupby("order_id")
            .agg(
                items_count=("order_id", "count"),
                total_freight=("freight_value", "sum"),
                total_sales=("price", "sum"),
            )
            .reset_index()
        )

        # Attach item-level metrics to orders.
        delivery_data = self.orders.merge(
            order_item_summary,
            on="order_id",
            how="left"
        )

        # Attach customer location.
        delivery_data = delivery_data.merge(
            self.customers[
                [
                    "customer_id",
                    "customer_state",
                    "customer_city",
                ]
            ],
            on="customer_id",
            how="left"
        )

        # Convert timestamps.
        date_columns = [
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ]

        for column in date_columns:
            delivery_data[column] = pd.to_datetime(
                delivery_data[column],
                errors="coerce"
            )

        # Convert item metrics to numeric.
        numeric_columns = [
            "items_count",
            "total_freight",
            "total_sales",
        ]

        for column in numeric_columns:
            delivery_data[column] = pd.to_numeric(
                delivery_data[column],
                errors="coerce"
            ).fillna(0)

        self.delivery_data = delivery_data

        # -----------------------------------------------------
        # STANDARDIZED DELIVERY POPULATION
        # -----------------------------------------------------
        # Use delivered orders with:
        # 1. Valid purchase timestamp
        # 2. Valid customer delivery timestamp
        # 3. Valid estimated delivery timestamp
        # 4. Non-negative actual delivery duration
        #
        # This aligns delivery analysis with the audited population.

        delivered_status = (
            delivery_data["order_status"] == "delivered"
        )

        valid_timestamps = (
            delivery_data["order_purchase_timestamp"].notna()
            & delivery_data[
                "order_delivered_customer_date"
            ].notna()
            & delivery_data[
                "order_estimated_delivery_date"
            ].notna()
        )

        actual_duration = (
            delivery_data[
                "order_delivered_customer_date"
            ]
            - delivery_data[
                "order_purchase_timestamp"
            ]
        )

        non_negative_duration = actual_duration >= pd.Timedelta(0)

        valid_delivery_mask = (
            delivered_status
            & valid_timestamps
            & non_negative_duration
        )

        self.delivered_data = delivery_data[
            valid_delivery_mask
        ].copy()

        # Calculate delivery metrics only on validated population.
        self._calculate_delivery_metrics()

        print("Delivery dataset prepared successfully.")
        print(
            "Standardized delivery population:",
            f"{len(self.delivered_data):,}"
        )

    # ---------------------------------------------------------
    # DELIVERY METRICS
    # ---------------------------------------------------------

    def _calculate_delivery_metrics(self):
        if self.delivered_data is None:
            self.prepare_data()

        delivered = self.delivered_data.copy()

        # Actual delivery time.
        delivered["actual_delivery_days"] = (
            delivered["order_delivered_customer_date"]
            - delivered["order_purchase_timestamp"]
        ).dt.total_seconds() / 86400

        # Estimated delivery time.
        delivered["estimated_delivery_days"] = (
            delivered["order_estimated_delivery_date"]
            - delivered["order_purchase_timestamp"]
        ).dt.total_seconds() / 86400

        # Delivery delay:
        # Positive = late
        # Zero = delivered exactly on estimate
        # Negative = delivered early
        delivered["delivery_delay_days"] = (
            delivered["order_delivered_customer_date"]
            - delivered["order_estimated_delivery_date"]
        ).dt.total_seconds() / 86400

        delivered["delivered_late"] = (
            delivered["delivery_delay_days"] > 0
        )

        delivered["delivered_on_time_or_early"] = (
            delivered["delivery_delay_days"] <= 0
        )

        delivered["delivery_month"] = (
            delivered["order_purchase_timestamp"]
            .dt.to_period("M")
        )

        self.delivered_data = delivered

    # ---------------------------------------------------------
    # DATA QUALITY / TIMESTAMP AUDIT
    # ---------------------------------------------------------

    def analyze_timestamp_integrity(self):
        if self.delivery_data is None:
            self.prepare_data()

        data = self.delivery_data

        delivered = data[
            data["order_status"] == "delivered"
        ].copy()

        # Timestamp sequence violations.
        carrier_before_purchase = (
            delivered["order_delivered_carrier_date"]
            < delivered["order_purchase_timestamp"]
        )

        customer_before_carrier = (
            delivered["order_delivered_customer_date"]
            < delivered["order_delivered_carrier_date"]
        )

        customer_before_purchase = (
            delivered["order_delivered_customer_date"]
            < delivered["order_purchase_timestamp"]
        )

        result = {
            "delivered_status_orders": len(delivered),

            "missing_purchase_timestamp": int(
                delivered[
                    "order_purchase_timestamp"
                ].isna().sum()
            ),

            "missing_approval_timestamp": int(
                delivered[
                    "order_approved_at"
                ].isna().sum()
            ),

            "missing_carrier_timestamp": int(
                delivered[
                    "order_delivered_carrier_date"
                ].isna().sum()
            ),

            "missing_customer_delivery_timestamp": int(
                delivered[
                    "order_delivered_customer_date"
                ].isna().sum()
            ),

            "missing_estimated_delivery_timestamp": int(
                delivered[
                    "order_estimated_delivery_date"
                ].isna().sum()
            ),

            "carrier_before_purchase": int(
                carrier_before_purchase.sum()
            ),

            "customer_before_carrier": int(
                customer_before_carrier.sum()
            ),

            "customer_before_purchase": int(
                customer_before_purchase.sum()
            ),

            "validated_delivery_population": len(
                self.delivered_data
            ),
        }

        return result

    # ---------------------------------------------------------
    # DELIVERY KPIs
    # ---------------------------------------------------------

    def analyze_delivery_kpis(self):
        if self.delivered_data is None:
            self.prepare_data()

        delivered = self.delivered_data

        valid_actual = delivered[
            delivered["actual_delivery_days"].notna()
            & (delivered["actual_delivery_days"] >= 0)
        ]

        valid_estimated = delivered[
            delivered["estimated_delivery_days"].notna()
            & (delivered["estimated_delivery_days"] >= 0)
        ]

        valid_delay = delivered[
            delivered["delivery_delay_days"].notna()
        ]

        total_orders = len(self.delivery_data)

        # Status-based delivered count, independent of the
        # standardized analytical population.
        delivered_status_orders = (
            self.delivery_data["order_status"] == "delivered"
        ).sum()

        validated_delivered_orders = len(delivered)

        late_orders = int(
            valid_delay["delivered_late"].sum()
        )

        on_time_or_early_orders = int(
            valid_delay[
                "delivered_on_time_or_early"
            ].sum()
        )

        late_rate = (
            late_orders / len(valid_delay) * 100
            if len(valid_delay) > 0
            else 0
        )

        on_time_rate = (
            on_time_or_early_orders / len(valid_delay) * 100
            if len(valid_delay) > 0
            else 0
        )

        average_actual_delivery_days = (
            valid_actual["actual_delivery_days"].mean()
            if len(valid_actual) > 0
            else 0
        )

        median_actual_delivery_days = (
            valid_actual["actual_delivery_days"].median()
            if len(valid_actual) > 0
            else 0
        )

        average_estimated_delivery_days = (
            valid_estimated["estimated_delivery_days"].mean()
            if len(valid_estimated) > 0
            else 0
        )

        average_delay_days = (
            valid_delay["delivery_delay_days"].mean()
            if len(valid_delay) > 0
            else 0
        )

        average_late_delay_days = (
            valid_delay.loc[
                valid_delay["delivered_late"],
                "delivery_delay_days"
            ].mean()
            if late_orders > 0
            else 0
        )

        average_freight = (
            self.delivery_data["total_freight"].mean()
        )

        total_freight = (
            self.delivery_data["total_freight"].sum()
        )

        total_sales = (
            self.delivery_data["total_sales"].sum()
        )

        freight_to_sales_pct = (
            total_freight / total_sales * 100
            if total_sales > 0
            else 0
        )

        return {
            "total_orders": total_orders,
            "delivered_status_orders": int(
                delivered_status_orders
            ),
            "validated_delivered_orders": (
                validated_delivered_orders
            ),
            "orders_without_valid_delivery_record": (
                int(delivered_status_orders)
                - validated_delivered_orders
            ),
            "valid_actual_delivery_records": len(
                valid_actual
            ),
            "valid_estimated_delivery_records": len(
                valid_estimated
            ),
            "valid_delay_records": len(valid_delay),
            "late_orders": late_orders,
            "on_time_or_early_orders": (
                on_time_or_early_orders
            ),
            "late_delivery_rate": late_rate,
            "on_time_delivery_rate": on_time_rate,
            "average_actual_delivery_days": (
                average_actual_delivery_days
            ),
            "median_actual_delivery_days": (
                median_actual_delivery_days
            ),
            "average_estimated_delivery_days": (
                average_estimated_delivery_days
            ),
            "average_delay_days": average_delay_days,
            "average_late_delay_days": (
                average_late_delay_days
            ),
            "total_freight": total_freight,
            "average_freight_per_order": average_freight,
            "freight_to_sales_pct": (
                freight_to_sales_pct
            ),
        }

    # ---------------------------------------------------------
    # DELIVERY PERFORMANCE BY STATE
    # ---------------------------------------------------------

    def analyze_delivery_by_state(self):
        if self.delivered_data is None:
            self.prepare_data()

        delivered = self.delivered_data.copy()

        valid = delivered[
            delivered["delivery_delay_days"].notna()
            & delivered["actual_delivery_days"].notna()
        ].copy()

        state_analysis = (
            valid
            .groupby("customer_state")
            .agg(
                delivered_orders=("order_id", "nunique"),
                average_actual_delivery_days=(
                    "actual_delivery_days",
                    "mean"
                ),
                median_actual_delivery_days=(
                    "actual_delivery_days",
                    "median"
                ),
                average_estimated_delivery_days=(
                    "estimated_delivery_days",
                    "mean"
                ),
                average_delay_days=(
                    "delivery_delay_days",
                    "mean"
                ),
                late_orders=("delivered_late", "sum"),
                total_freight=("total_freight", "sum"),
                total_sales=("total_sales", "sum"),
            )
            .reset_index()
        )

        state_analysis["late_delivery_rate_pct"] = (
            state_analysis["late_orders"]
            / state_analysis["delivered_orders"]
            * 100
        )

        state_analysis["freight_to_sales_pct"] = (
            state_analysis["total_freight"]
            / state_analysis["total_sales"].replace(0, pd.NA)
            * 100
        )

        state_analysis = state_analysis.sort_values(
            "average_actual_delivery_days",
            ascending=False
        )

        self.state_analysis = state_analysis

        return state_analysis

    # ---------------------------------------------------------
    # MONTHLY DELIVERY TRENDS
    # ---------------------------------------------------------

    def analyze_monthly_delivery(self):
        if self.delivered_data is None:
            self.prepare_data()

        delivered = self.delivered_data.copy()

        valid = delivered[
            delivered["delivery_month"].notna()
            & delivered["actual_delivery_days"].notna()
            & delivered["delivery_delay_days"].notna()
        ].copy()

        monthly_analysis = (
            valid
            .groupby("delivery_month")
            .agg(
                delivered_orders=("order_id", "nunique"),
                average_actual_delivery_days=(
                    "actual_delivery_days",
                    "mean"
                ),
                median_actual_delivery_days=(
                    "actual_delivery_days",
                    "median"
                ),
                average_estimated_delivery_days=(
                    "estimated_delivery_days",
                    "mean"
                ),
                average_delay_days=(
                    "delivery_delay_days",
                    "mean"
                ),
                late_orders=("delivered_late", "sum"),
                total_freight=("total_freight", "sum"),
            )
            .reset_index()
        )

        monthly_analysis["late_delivery_rate_pct"] = (
            monthly_analysis["late_orders"]
            / monthly_analysis["delivered_orders"]
            * 100
        )

        monthly_analysis["delivery_month"] = (
            monthly_analysis["delivery_month"].astype(str)
        )

        self.monthly_analysis = monthly_analysis

        return monthly_analysis

    # ---------------------------------------------------------
    # LATE DELIVERY ANALYSIS
    # ---------------------------------------------------------

    def analyze_late_deliveries(self):
        if self.delivered_data is None:
            self.prepare_data()

        late_orders = (
            self.delivered_data[
                self.delivered_data["delivered_late"]
            ]
            .sort_values(
                "delivery_delay_days",
                ascending=False
            )
        )

        return late_orders

    # ---------------------------------------------------------
    # DELIVERY STATUS ANALYSIS
    # ---------------------------------------------------------

    def analyze_order_status(self):
        if self.delivery_data is None:
            self.prepare_data()

        status_analysis = (
            self.delivery_data["order_status"]
            .value_counts(dropna=False)
            .reset_index()
        )

        status_analysis.columns = [
            "order_status",
            "orders"
        ]

        status_analysis["order_share_pct"] = (
            status_analysis["orders"]
            / status_analysis["orders"].sum()
            * 100
        )

        return status_analysis

    # ---------------------------------------------------------
    # REPORT GENERATION
    # ---------------------------------------------------------

    def generate_report(self):
        if self.delivery_data is None:
            self.prepare_data()

        kpis = self.analyze_delivery_kpis()
        state_analysis = self.analyze_delivery_by_state()
        monthly_analysis = self.analyze_monthly_delivery()
        late_orders = self.analyze_late_deliveries()
        status_analysis = self.analyze_order_status()
        timestamp_audit = self.analyze_timestamp_integrity()

        print("\n" + "=" * 65)
        print("INTELLIQ | DELIVERY & LOGISTICS ANALYSIS")
        print("=" * 65)

        # -----------------------------------------------------
        # KPIs
        # -----------------------------------------------------

        print("\nDELIVERY KPIs")
        print("-" * 65)

        print(f"Total Orders: {kpis['total_orders']:,}")

        print(
            f"Orders with Delivered Status: "
            f"{kpis['delivered_status_orders']:,}"
        )

        print(
            f"Validated Delivery Population: "
            f"{kpis['validated_delivered_orders']:,}"
        )

        print(
            f"Orders Without Valid Delivery Record: "
            f"{kpis['orders_without_valid_delivery_record']:,}"
        )

        print(
            f"Valid Delivery Records: "
            f"{kpis['valid_delay_records']:,}"
        )

        print(
            f"Late Orders: "
            f"{kpis['late_orders']:,}"
        )

        print(
            f"On-Time or Early Orders: "
            f"{kpis['on_time_or_early_orders']:,}"
        )

        print(
            f"Late Delivery Rate: "
            f"{kpis['late_delivery_rate']:.2f}%"
        )

        print(
            f"On-Time/Early Delivery Rate: "
            f"{kpis['on_time_delivery_rate']:.2f}%"
        )

        print(
            f"Average Actual Delivery Time: "
            f"{kpis['average_actual_delivery_days']:.2f} days"
        )

        print(
            f"Median Actual Delivery Time: "
            f"{kpis['median_actual_delivery_days']:.2f} days"
        )

        print(
            f"Average Estimated Delivery Time: "
            f"{kpis['average_estimated_delivery_days']:.2f} days"
        )

        print(
            f"Average Delivery Delay: "
            f"{kpis['average_delay_days']:.2f} days"
        )

        print(
            f"Average Delay Among Late Orders: "
            f"{kpis['average_late_delay_days']:.2f} days"
        )

        print(
            f"Total Freight: "
            f"R$ {kpis['total_freight']:,.2f}"
        )

        print(
            f"Average Freight per Order: "
            f"R$ {kpis['average_freight_per_order']:,.2f}"
        )

        print(
            f"Freight-to-Sales Ratio: "
            f"{kpis['freight_to_sales_pct']:.2f}%"
        )

        # -----------------------------------------------------
        # TIMESTAMP AUDIT
        # -----------------------------------------------------

        print("\nDELIVERY TIMESTAMP INTEGRITY")
        print("-" * 65)

        for metric, value in timestamp_audit.items():
            print(f"{metric.replace('_', ' ').title()}: {value:,}")

        # -----------------------------------------------------
        # STATUS
        # -----------------------------------------------------

        print("\nORDER STATUS DISTRIBUTION")
        print("-" * 65)

        print(
            status_analysis.to_string(
                index=False,
                formatters={
                    "order_share_pct": "{:.2f}%".format
                }
            )
        )

        # -----------------------------------------------------
        # STATE PERFORMANCE
        # -----------------------------------------------------

        print("\nDELIVERY PERFORMANCE BY CUSTOMER STATE")
        print("-" * 65)

        print(
            state_analysis.head(15).to_string(
                index=False,
                formatters={
                    "average_actual_delivery_days": "{:.2f}".format,
                    "median_actual_delivery_days": "{:.2f}".format,
                    "average_estimated_delivery_days": "{:.2f}".format,
                    "average_delay_days": "{:.2f}".format,
                    "late_delivery_rate_pct": "{:.2f}%".format,
                    "total_freight": "{:,.2f}".format,
                    "freight_to_sales_pct": "{:.2f}%".format,
                }
            )
        )

        # -----------------------------------------------------
        # MONTHLY ANALYSIS
        # -----------------------------------------------------

        print("\nMONTHLY DELIVERY PERFORMANCE")
        print("-" * 65)

        print(
            monthly_analysis.to_string(
                index=False,
                formatters={
                    "average_actual_delivery_days": "{:.2f}".format,
                    "median_actual_delivery_days": "{:.2f}".format,
                    "average_estimated_delivery_days": "{:.2f}".format,
                    "average_delay_days": "{:.2f}".format,
                    "late_delivery_rate_pct": "{:.2f}%".format,
                    "total_freight": "{:,.2f}".format,
                }
            )
        )

        # -----------------------------------------------------
        # LATE ORDERS
        # -----------------------------------------------------

        print("\nTOP 10 LONGEST DELIVERY DELAYS")
        print("-" * 65)

        late_columns = [
            "order_id",
            "customer_state",
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
            "actual_delivery_days",
            "estimated_delivery_days",
            "delivery_delay_days",
            "total_freight",
            "total_sales",
        ]

        print(
            late_orders[late_columns]
            .head(10)
            .to_string(
                index=False,
                formatters={
                    "actual_delivery_days": "{:.2f}".format,
                    "estimated_delivery_days": "{:.2f}".format,
                    "delivery_delay_days": "{:.2f}".format,
                    "total_freight": "{:,.2f}".format,
                    "total_sales": "{:,.2f}".format,
                }
            )
        )

        print("\nDelivery analysis completed successfully.")


if __name__ == "__main__":
    analyzer = DeliveryAnalyzer()
    analyzer.generate_report()