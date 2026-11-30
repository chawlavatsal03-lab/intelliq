
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "olist"

MIN_ORDERS_FOR_GROWTH = 100


# ============================================================
# DATA LOADING
# ============================================================

def load_orders():
    return pd.read_csv(DATA_DIR / "olist_orders_dataset.csv")


def load_order_items():
    return pd.read_csv(DATA_DIR / "olist_order_items_dataset.csv")


# ============================================================
# ORDER STATUS ANALYSIS
# ============================================================

def analyze_order_status(orders):
    status_counts = orders["order_status"].value_counts()
    status_percentages = (
        orders["order_status"]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
    )

    return pd.DataFrame({
        "orders": status_counts,
        "percentage": status_percentages
    })


def generate_order_kpis(orders):
    total_orders = len(orders)

    delivered_orders = (orders["order_status"] == "delivered").sum()
    canceled_orders = (orders["order_status"] == "canceled").sum()
    unavailable_orders = (orders["order_status"] == "unavailable").sum()

    delivered_status_rate = (
        delivered_orders / total_orders * 100
        if total_orders > 0
        else 0
    )

    print("\n" + "=" * 60)
    print("INTELLIQ | ORDER PERFORMANCE SUMMARY")
    print("=" * 60)

    print(f"Total Orders: {total_orders:,}")
    print(f"Delivered Orders: {delivered_orders:,}")
    print(f"Canceled Orders: {canceled_orders:,}")
    print(f"Unavailable Orders: {unavailable_orders:,}")
    print(f"Delivered Status Rate: {delivered_status_rate:.2f}%")

    print("\nORDER STATUS BREAKDOWN")
    print("-" * 60)
    print(analyze_order_status(orders))


# ============================================================
# SALES ANALYSIS
# ============================================================

def generate_sales_kpis(order_items):
    total_items_sold = len(order_items)
    total_item_sales = order_items["price"].sum()
    total_freight = order_items["freight_value"].sum()
    unique_orders = order_items["order_id"].nunique()

    average_item_price = (
        order_items["price"].mean()
        if total_items_sold > 0
        else 0
    )

    average_order_item_value = (
        total_item_sales / unique_orders
        if unique_orders > 0
        else 0
    )

    print("\n" + "=" * 60)
    print("INTELLIQ | SALES PERFORMANCE SUMMARY")
    print("=" * 60)

    print(f"Total Items Sold: {total_items_sold:,}")
    print(f"Orders Containing Items: {unique_orders:,}")
    print(f"Total Item Sales: {total_item_sales:,.2f}")
    print(f"Total Freight Value: {total_freight:,.2f}")
    print(f"Average Item Price: {average_item_price:,.2f}")
    print(f"Average Order Item Value: {average_order_item_value:,.2f}")


# ============================================================
# MONTHLY SALES ANALYSIS
# ============================================================

def generate_monthly_sales(orders, order_items):
    orders = orders.copy()

    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"],
        errors="coerce"
    )

    sales_data = order_items.merge(
        orders[["order_id", "order_purchase_timestamp"]],
        on="order_id",
        how="inner"
    )

    sales_data = sales_data.dropna(
        subset=["order_purchase_timestamp"]
    )

    sales_data["sales_month"] = (
        sales_data["order_purchase_timestamp"].dt.to_period("M")
    )

    monthly_sales = (
        sales_data
        .groupby("sales_month")
        .agg(
            total_sales=("price", "sum"),
            total_freight=("freight_value", "sum"),
            items_sold=("order_id", "count"),
            orders=("order_id", "nunique")
        )
    )

    # Create a continuous calendar of months
    complete_month_range = pd.period_range(
        start=monthly_sales.index.min(),
        end=monthly_sales.index.max(),
        freq="M"
    )

    monthly_sales = monthly_sales.reindex(
        complete_month_range,
        fill_value=0
    )

    monthly_sales.index.name = "sales_month"
    monthly_sales = monthly_sales.reset_index()

    # Average sales per order
    monthly_sales["average_sales_per_order"] = (
        monthly_sales["total_sales"]
        / monthly_sales["orders"].replace(0, pd.NA)
    ).fillna(0)

    # ========================================================
    # PERIOD QUALITY FLAGS
    # ========================================================

    first_month = monthly_sales["sales_month"].min()
    last_month = monthly_sales["sales_month"].max()

    monthly_sales["period_flag"] = "Complete candidate"

    monthly_sales.loc[
        monthly_sales["sales_month"] == first_month,
        "period_flag"
    ] = "Potentially incomplete - start"

    monthly_sales.loc[
        monthly_sales["sales_month"] == last_month,
        "period_flag"
    ] = "Potentially incomplete - end"

    monthly_sales.loc[
        monthly_sales["orders"] == 0,
        "period_flag"
    ] = "Missing month"

    # ========================================================
    # PREVIOUS MONTH DATA
    # ========================================================

    monthly_sales["previous_month"] = (
        monthly_sales["sales_month"].shift(1)
    )

    monthly_sales["previous_sales"] = (
        monthly_sales["total_sales"].shift(1)
    )

    monthly_sales["previous_orders"] = (
        monthly_sales["orders"].shift(1)
    )

    monthly_sales["previous_average_sales_per_order"] = (
        monthly_sales["average_sales_per_order"].shift(1)
    )

    # Check calendar continuity
    monthly_sales["consecutive_months"] = (
        monthly_sales["sales_month"].astype("int64")
        - monthly_sales["previous_month"].astype("int64")
        == 1
    )

    # ========================================================
    # GROWTH ELIGIBILITY
    # ========================================================

    monthly_sales["growth_eligible"] = (
        (monthly_sales["orders"] >= MIN_ORDERS_FOR_GROWTH)
        & (monthly_sales["previous_orders"] >= MIN_ORDERS_FOR_GROWTH)
        & monthly_sales["consecutive_months"]
        & (monthly_sales["period_flag"] == "Complete candidate")
        & (monthly_sales["previous_sales"] > 0)
        & (monthly_sales["previous_average_sales_per_order"] > 0)
    )

    # ========================================================
    # GROWTH CALCULATIONS
    # ========================================================

    monthly_sales["sales_growth_pct"] = pd.NA
    monthly_sales["order_growth_pct"] = pd.NA
    monthly_sales["aov_growth_pct"] = pd.NA

    eligible = monthly_sales["growth_eligible"]

    monthly_sales.loc[eligible, "sales_growth_pct"] = (
        (
            monthly_sales.loc[eligible, "total_sales"]
            / monthly_sales.loc[eligible, "previous_sales"]
            - 1
        ) * 100
    )

    monthly_sales.loc[eligible, "order_growth_pct"] = (
        (
            monthly_sales.loc[eligible, "orders"]
            / monthly_sales.loc[eligible, "previous_orders"]
            - 1
        ) * 100
    )

    monthly_sales.loc[eligible, "aov_growth_pct"] = (
        (
            monthly_sales.loc[eligible, "average_sales_per_order"]
            / monthly_sales.loc[
                eligible, "previous_average_sales_per_order"
            ]
            - 1
        ) * 100
    )

    # ========================================================
    # MONTHLY SALES REPORT
    # ========================================================

    print("\n" + "=" * 60)
    print("INTELLIQ | MONTHLY SALES TREND")
    print("=" * 60)

    report_columns = [
        "sales_month",
        "total_sales",
        "total_freight",
        "items_sold",
        "orders",
        "average_sales_per_order",
        "sales_growth_pct",
        "order_growth_pct",
        "aov_growth_pct",
        "period_flag"
    ]

    def format_growth(value):
        if pd.isna(value):
            return "N/A"
        return f"{value:+.2f}%"

    print(
        monthly_sales[report_columns].to_string(
            index=False,
            formatters={
                "total_sales": "{:,.2f}".format,
                "total_freight": "{:,.2f}".format,
                "average_sales_per_order": "{:,.2f}".format,
                "sales_growth_pct": format_growth,
                "order_growth_pct": format_growth,
                "aov_growth_pct": format_growth
            }
        )
    )

    # ========================================================
    # TOP 5 SALES MONTHS
    # ========================================================

    top_months = monthly_sales.nlargest(
        5,
        "total_sales"
    )

    print("\n" + "=" * 60)
    print("INTELLIQ | TOP 5 SALES MONTHS")
    print("=" * 60)

    print(
        top_months[
            [
                "sales_month",
                "total_sales",
                "orders",
                "average_sales_per_order"
            ]
        ].to_string(
            index=False,
            formatters={
                "total_sales": "{:,.2f}".format,
                "average_sales_per_order": "{:,.2f}".format
            }
        )
    )

    # ========================================================
    # GROWTH HIGHLIGHTS
    # ========================================================

    valid_growth = monthly_sales.dropna(
        subset=["sales_growth_pct"]
    )

    print("\n" + "=" * 60)
    print("INTELLIQ | GROWTH HIGHLIGHTS")
    print("=" * 60)

    if not valid_growth.empty:
        best_growth = valid_growth.loc[
            valid_growth["sales_growth_pct"].idxmax()
        ]

        worst_growth = valid_growth.loc[
            valid_growth["sales_growth_pct"].idxmin()
        ]

        print(
            f"Highest Sales Growth: "
            f"{best_growth['sales_month']} "
            f"({best_growth['sales_growth_pct']:+.2f}%)"
        )

        print(
            f"Lowest Sales Growth: "
            f"{worst_growth['sales_month']} "
            f"({worst_growth['sales_growth_pct']:+.2f}%)"
        )
    else:
        print("No eligible months available for growth comparison.")

    # ========================================================
    # DATA QUALITY SUMMARY
    # ========================================================

    print("\n" + "=" * 60)
    print("INTELLIQ | PERIOD QUALITY SUMMARY")
    print("=" * 60)

    print(f"Minimum orders required: {MIN_ORDERS_FOR_GROWTH}")

    print(
        f"Months eligible for growth analysis: "
        f"{monthly_sales['growth_eligible'].sum()}"
    )

    print(
        f"Months excluded from growth analysis: "
        f"{(~monthly_sales['growth_eligible']).sum()}"
    )

    print("\nExcluded months:")

    excluded_months = monthly_sales.loc[
        ~monthly_sales["growth_eligible"],
        ["sales_month", "orders", "period_flag"]
    ]

    print(excluded_months.to_string(index=False))

    return monthly_sales


# ============================================================
# MAIN EXECUTION
# ============================================================

def main():
    orders = load_orders()
    order_items = load_order_items()

    generate_order_kpis(orders)
    generate_sales_kpis(order_items)

    generate_monthly_sales(
        orders,
        order_items
    )


if __name__ == "__main__":
    main()
