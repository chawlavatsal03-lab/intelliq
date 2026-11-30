
from pathlib import Path

import pandas as pd


# ============================================================
# PATH CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data" / "olist"

ORDERS_FILE = DATA_DIR / "olist_orders_dataset.csv"
REVIEWS_FILE = DATA_DIR / "olist_order_reviews_dataset.csv"
CUSTOMERS_FILE = DATA_DIR / "olist_customers_dataset.csv"
ORDER_ITEMS_FILE = DATA_DIR / "olist_order_items_dataset.csv"


# ============================================================
# DATA LOADING
# ============================================================

def load_data():

    orders = pd.read_csv(ORDERS_FILE)
    reviews = pd.read_csv(REVIEWS_FILE)
    customers = pd.read_csv(CUSTOMERS_FILE)
    order_items = pd.read_csv(ORDER_ITEMS_FILE)

    return orders, reviews, customers, order_items


# ============================================================
# DATA PREPARATION
# ============================================================

def prepare_dataset(orders, reviews, customers, order_items):

    print("\n[DATA PREPARATION]")
    print("-" * 70)

    original_orders = len(orders)

    # --------------------------------------------------------
    # 1. KEEP DELIVERED ORDERS WITH VALID DELIVERY TIMESTAMPS
    # --------------------------------------------------------

    delivered = orders[
        (orders["order_status"] == "delivered")
        & orders["order_delivered_customer_date"].notna()
        & orders["order_purchase_timestamp"].notna()
        & orders["order_estimated_delivery_date"].notna()
    ].copy()

    print(f"Original orders: {original_orders:,}")
    print(f"Delivered orders with valid timestamps: {len(delivered):,}")

    # --------------------------------------------------------
    # 2. CONVERT TIMESTAMPS
    # --------------------------------------------------------

    date_columns = [
        "order_purchase_timestamp",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    for column in date_columns:
        delivered[column] = pd.to_datetime(
            delivered[column],
            errors="coerce"
        )

    delivered = delivered.dropna(subset=date_columns)

    # --------------------------------------------------------
    # 3. DERIVE DELIVERY METRICS
    # --------------------------------------------------------

    delivered["actual_delivery_days"] = (
        delivered["order_delivered_customer_date"]
        - delivered["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400

    delivered["estimated_delivery_days"] = (
        delivered["order_estimated_delivery_date"]
        - delivered["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400

    delivered["delay_days"] = (
        delivered["order_delivered_customer_date"]
        - delivered["order_estimated_delivery_date"]
    ).dt.total_seconds() / 86400

    delivered["is_late"] = delivered["delay_days"] > 0

    delivered["delivery_status"] = delivered["is_late"].map(
        {
            True: "Late",
            False: "On-time/Early",
        }
    )

    # --------------------------------------------------------
    # 4. DELAY SEVERITY BUCKETS
    # --------------------------------------------------------

    delivered["delay_bucket"] = pd.cut(
        delivered["delay_days"],
        bins=[
            float("-inf"),
            0,
            3,
            7,
            15,
            float("inf"),
        ],
        labels=[
            "On-time/Early",
            "1-3 Days Late",
            "4-7 Days Late",
            "8-15 Days Late",
            "15+ Days Late",
        ],
        right=True,
    )

    # --------------------------------------------------------
    # 5. LATEST REVIEW PER ORDER
    # --------------------------------------------------------

    reviews["review_creation_date"] = pd.to_datetime(
        reviews["review_creation_date"],
        errors="coerce"
    )

    reviews["review_answer_timestamp"] = pd.to_datetime(
        reviews["review_answer_timestamp"],
        errors="coerce"
    )

    reviews = reviews.sort_values(
        [
            "review_answer_timestamp",
            "review_creation_date",
        ],
        na_position="first"
    )

    latest_reviews = reviews.drop_duplicates(
        subset="order_id",
        keep="last"
    )

    latest_reviews = latest_reviews[
        ["order_id", "review_score"]
    ]

    # --------------------------------------------------------
    # 6. CUSTOMER GEOGRAPHY
    # --------------------------------------------------------

    customer_data = customers[
        ["customer_id", "customer_state"]
    ].drop_duplicates(subset="customer_id")

    delivered = delivered.merge(
        customer_data,
        on="customer_id",
        how="left"
    )

    # --------------------------------------------------------
    # 7. ORDER ITEM AGGREGATION
    # --------------------------------------------------------

    item_summary = (
        order_items.groupby("order_id")
        .agg(
            item_count=("order_item_id", "count"),
            order_item_value=("price", "sum"),
            order_freight_value=("freight_value", "sum"),
        )
        .reset_index()
    )

    delivered = delivered.merge(
        item_summary,
        on="order_id",
        how="left"
    )

    # --------------------------------------------------------
    # 8. REVIEW JOIN
    # --------------------------------------------------------

    delivered = delivered.merge(
        latest_reviews,
        on="order_id",
        how="left"
    )

    # --------------------------------------------------------
    # 9. REVIEW CLASSIFICATION
    # --------------------------------------------------------

    delivered["negative_review"] = (
        delivered["review_score"].isin([1, 2])
    )

    delivered["one_star_review"] = (
        delivered["review_score"] == 1
    )

    delivered["positive_review"] = (
        delivered["review_score"].isin([4, 5])
    )

    print(f"Final order-level dataset: {len(delivered):,}")
    print(
        f"Orders with reviews: "
        f"{delivered['review_score'].notna().sum():,}"
    )
    print(
        f"Orders without reviews: "
        f"{delivered['review_score'].isna().sum():,}"
    )

    return delivered


# ============================================================
# OVERALL DELIVERY VS SATISFACTION
# ============================================================

def analyze_overall(df):

    print("\n" + "=" * 70)
    print("1. DELIVERY PERFORMANCE VS CUSTOMER SATISFACTION")
    print("=" * 70)

    reviewed = df[df["review_score"].notna()].copy()

    summary = (
        reviewed.groupby("delivery_status")
        .agg(
            orders=("order_id", "count"),
            average_review=("review_score", "mean"),
            median_review=("review_score", "median"),
            negative_reviews=("negative_review", "sum"),
            one_star_reviews=("one_star_review", "sum"),
            positive_reviews=("positive_review", "sum"),
        )
    )

    summary["negative_review_rate_pct"] = (
        summary["negative_reviews"]
        / summary["orders"]
        * 100
    )

    summary["one_star_rate_pct"] = (
        summary["one_star_reviews"]
        / summary["orders"]
        * 100
    )

    summary["positive_review_rate_pct"] = (
        summary["positive_reviews"]
        / summary["orders"]
        * 100
    )

    print("\nDELIVERY STATUS VS REVIEW PERFORMANCE")
    print("-" * 70)

    print(summary.round(2).to_string())

    # --------------------------------------------------------
    # COMPARISON
    # --------------------------------------------------------

    if "Late" in summary.index and "On-time/Early" in summary.index:

        late_avg = summary.loc["Late", "average_review"]
        ontime_avg = summary.loc["On-time/Early", "average_review"]

        late_negative = summary.loc[
            "Late", "negative_review_rate_pct"
        ]

        ontime_negative = summary.loc[
            "On-time/Early", "negative_review_rate_pct"
        ]

        print("\nDIRECT COMPARISON")
        print("-" * 70)

        print(
            f"Review score difference: "
            f"{ontime_avg - late_avg:.2f} points"
        )

        print(
            f"Negative review rate difference: "
            f"{late_negative - ontime_negative:.2f} percentage points"
        )

        if ontime_negative > 0:
            print(
                f"Late negative review rate relative to on-time: "
                f"{late_negative / ontime_negative:.2f}x"
            )


# ============================================================
# DELAY SEVERITY ANALYSIS
# ============================================================

def analyze_delay_severity(df):

    print("\n" + "=" * 70)
    print("2. DELIVERY DELAY SEVERITY VS CUSTOMER SATISFACTION")
    print("=" * 70)

    reviewed = df[df["review_score"].notna()].copy()

    severity_summary = (
        reviewed.groupby("delay_bucket", observed=False)
        .agg(
            orders=("order_id", "count"),
            average_review=("review_score", "mean"),
            negative_reviews=("negative_review", "sum"),
            one_star_reviews=("one_star_review", "sum"),
            average_actual_delivery_days=("actual_delivery_days", "mean"),
            average_delay_days=("delay_days", "mean"),
        )
    )

    severity_summary["negative_review_rate_pct"] = (
        severity_summary["negative_reviews"]
        / severity_summary["orders"]
        * 100
    )

    severity_summary["one_star_rate_pct"] = (
        severity_summary["one_star_reviews"]
        / severity_summary["orders"]
        * 100
    )

    print("\nDELAY BUCKET PERFORMANCE")
    print("-" * 70)

    print(severity_summary.round(2).to_string())


# ============================================================
# DELIVERY TIME ANALYSIS
# ============================================================

def analyze_delivery_time(df):

    print("\n" + "=" * 70)
    print("3. ACTUAL DELIVERY TIME VS REVIEW SCORE")
    print("=" * 70)

    reviewed = df[df["review_score"].notna()].copy()

    # --------------------------------------------------------
    # DELIVERY TIME BANDS
    # --------------------------------------------------------

    reviewed["delivery_time_band"] = pd.cut(
        reviewed["actual_delivery_days"],
        bins=[
            0,
            5,
            10,
            15,
            20,
            30,
            45,
            float("inf"),
        ],
        labels=[
            "0-5 Days",
            "5-10 Days",
            "10-15 Days",
            "15-20 Days",
            "20-30 Days",
            "30-45 Days",
            "45+ Days",
        ],
        right=False,
    )

    time_summary = (
        reviewed.groupby("delivery_time_band", observed=False)
        .agg(
            orders=("order_id", "count"),
            average_review=("review_score", "mean"),
            negative_reviews=("negative_review", "sum"),
            average_delay=("delay_days", "mean"),
        )
    )

    time_summary["negative_review_rate_pct"] = (
        time_summary["negative_reviews"]
        / time_summary["orders"]
        * 100
    )

    print("\nDELIVERY TIME BANDS")
    print("-" * 70)

    print(time_summary.round(2).to_string())

    # --------------------------------------------------------
    # CORRELATION
    # --------------------------------------------------------

    delay_correlation = reviewed[
        ["delay_days", "review_score"]
    ].corr(method="pearson").iloc[0, 1]

    delivery_time_correlation = reviewed[
        ["actual_delivery_days", "review_score"]
    ].corr(method="pearson").iloc[0, 1]

    delay_rank_correlation = reviewed[
        ["delay_days", "review_score"]
    ].corr(method="spearman").iloc[0, 1]

    print("\nCORRELATION ANALYSIS")
    print("-" * 70)

    print(
        f"Pearson: delay days vs review score: "
        f"{delay_correlation:.4f}"
    )

    print(
        f"Pearson: delivery days vs review score: "
        f"{delivery_time_correlation:.4f}"
    )

    print(
        f"Spearman: delay days vs review score: "
        f"{delay_rank_correlation:.4f}"
    )


# ============================================================
# STATE-LEVEL ANALYSIS
# ============================================================

def analyze_geography(df):

    print("\n" + "=" * 70)
    print("4. STATE-LEVEL DELIVERY VS CUSTOMER SATISFACTION")
    print("=" * 70)

    reviewed = df[df["review_score"].notna()].copy()

    state_summary = (
        reviewed.groupby("customer_state")
        .agg(
            orders=("order_id", "count"),
            late_orders=("is_late", "sum"),
            average_review=("review_score", "mean"),
            negative_reviews=("negative_review", "sum"),
            one_star_reviews=("one_star_review", "sum"),
            average_delivery_days=("actual_delivery_days", "mean"),
        )
    )

    state_summary["late_rate_pct"] = (
        state_summary["late_orders"]
        / state_summary["orders"]
        * 100
    )

    state_summary["negative_review_rate_pct"] = (
        state_summary["negative_reviews"]
        / state_summary["orders"]
        * 100
    )

    state_summary["one_star_rate_pct"] = (
        state_summary["one_star_reviews"]
        / state_summary["orders"]
        * 100
    )

    # --------------------------------------------------------
    # MINIMUM SAMPLE SIZE
    # --------------------------------------------------------

    qualified_states = state_summary[
        state_summary["orders"] >= 100
    ].copy()

    print("\nSTATES WITH HIGHEST LATE DELIVERY RATE (MIN 100 ORDERS)")
    print("-" * 70)

    print(
        qualified_states.sort_values(
            "late_rate_pct",
            ascending=False
        )[
            [
                "orders",
                "late_rate_pct",
                "average_review",
                "negative_review_rate_pct",
            ]
        ].head(10).round(2).to_string()
    )

    print("\nSTATES WITH LOWEST CUSTOMER SATISFACTION (MIN 100 ORDERS)")
    print("-" * 70)

    print(
        qualified_states.sort_values(
            "average_review"
        )[
            [
                "orders",
                "late_rate_pct",
                "average_review",
                "negative_review_rate_pct",
            ]
        ].head(10).round(2).to_string()
    )


# ============================================================
# CATEGORY-LEVEL ANALYSIS
# ============================================================

def analyze_order_value_vs_delivery(df):

    print("\n" + "=" * 70)
    print("5. ORDER VALUE VS DELIVERY EXPERIENCE")
    print("=" * 70)

    reviewed = df[df["review_score"].notna()].copy()

    reviewed["order_value_band"] = pd.cut(
        reviewed["order_item_value"],
        bins=[
            0,
            50,
            100,
            250,
            500,
            1000,
            float("inf"),
        ],
        labels=[
            "R$ 0-50",
            "R$ 50-100",
            "R$ 100-250",
            "R$ 250-500",
            "R$ 500-1,000",
            "R$ 1,000+",
        ],
        include_lowest=True,
    )

    value_summary = (
        reviewed.groupby("order_value_band", observed=False)
        .agg(
            orders=("order_id", "count"),
            late_orders=("is_late", "sum"),
            average_review=("review_score", "mean"),
            negative_reviews=("negative_review", "sum"),
        )
    )

    value_summary["late_rate_pct"] = (
        value_summary["late_orders"]
        / value_summary["orders"]
        * 100
    )

    value_summary["negative_review_rate_pct"] = (
        value_summary["negative_reviews"]
        / value_summary["orders"]
        * 100
    )

    print("\nORDER VALUE VS DELIVERY AND REVIEW")
    print("-" * 70)

    print(value_summary.round(2).to_string())


# ============================================================
# DATA QUALITY CHECKS
# ============================================================

def analyze_data_quality(df):

    print("\n" + "=" * 70)
    print("6. DATA QUALITY VALIDATION")
    print("=" * 70)

    print(f"Orders in analytical dataset: {len(df):,}")
    print(f"Unique order IDs: {df['order_id'].nunique():,}")
    print(
        f"Duplicate order IDs: "
        f"{df['order_id'].duplicated().sum():,}"
    )

    print(
        f"Missing customer state: "
        f"{df['customer_state'].isna().sum():,}"
    )

    print(
        f"Missing review scores: "
        f"{df['review_score'].isna().sum():,}"
    )

    print(
        f"Negative delivery days: "
        f"{(df['actual_delivery_days'] < 0).sum():,}"
    )

    print(
        f"Negative delay days: "
        f"{(df['delay_days'] < 0).sum():,}"
    )

    print(
        f"Missing item values: "
        f"{df['order_item_value'].isna().sum():,}"
    )

    print(
        f"Orders with zero items: "
        f"{(df['item_count'].fillna(0) == 0).sum():,}"
    )


# ============================================================
# EXECUTION
# ============================================================

def run_analysis():

    orders, reviews, customers, order_items = load_data()

    df = prepare_dataset(
        orders,
        reviews,
        customers,
        order_items
    )

    analyze_data_quality(df)
    analyze_overall(df)
    analyze_delay_severity(df)
    analyze_delivery_time(df)
    analyze_geography(df)
    analyze_order_value_vs_delivery(df)

    print("\n" + "=" * 70)
    print("INTELLIQ | MODULE 08 COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    run_analysis()
