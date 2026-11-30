
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data" / "olist"


def load_data():
    orders = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv")
    payments = pd.read_csv(DATA_DIR / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(DATA_DIR / "olist_order_reviews_dataset.csv")
    items = pd.read_csv(DATA_DIR / "olist_order_items_dataset.csv")

    return orders, payments, reviews, items


def print_section(title):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def analyze_payment_exceptions(orders, payments, items):
    print_section("1. PAYMENT EXCEPTIONS")

    payment_order_ids = set(payments["order_id"].dropna().unique())
    item_order_ids = set(items["order_id"].dropna().unique())

    payment_only_ids = payment_order_ids - item_order_ids

    payment_only_orders = orders[
        orders["order_id"].isin(payment_only_ids)
    ].copy()

    print(f"Payment-only orders: {len(payment_only_ids)}")

    print("\nStatus distribution:")
    print(
        payment_only_orders["order_status"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nPayment value by status:")
    payment_only_values = (
        payments[payments["order_id"].isin(payment_only_ids)]
        .groupby("order_id")["payment_value"]
        .sum()
    )

    payment_only_orders = payment_only_orders.merge(
        payment_only_values.rename("payment_value"),
        on="order_id",
        how="left",
    )

    print(
        payment_only_orders.groupby("order_status")["payment_value"]
        .agg(["count", "sum", "mean", "median"])
        .round(2)
        .to_string()
    )

    print("\nSample payment-only orders:")
    print(
        payment_only_orders[
            ["order_id", "order_status", "payment_value"]
        ]
        .sort_values("payment_value", ascending=False)
        .head(20)
        .to_string(index=False)
    )


def analyze_review_exceptions(reviews):
    print_section("2. REVIEW EXCEPTIONS")

    duplicate_review_ids = reviews[
        reviews["review_id"].duplicated(keep=False)
    ].copy()

    print(f"Total review rows: {len(reviews):,}")
    print(f"Duplicate review ID rows: {len(duplicate_review_ids):,}")
    print(
        f"Unique duplicate review IDs: "
        f"{duplicate_review_ids['review_id'].nunique():,}"
    )

    if duplicate_review_ids.empty:
        print("No duplicate review IDs found.")
        return

    print("\nDuplicate review ID frequency:")
    print(
        duplicate_review_ids.groupby("review_id")
        .size()
        .sort_values(ascending=False)
        .head(20)
        .to_string()
    )

    comparison_columns = [
        "review_id",
        "order_id",
        "review_score",
        "review_comment_title",
        "review_comment_message",
        "review_creation_date",
        "review_answer_timestamp",
    ]

    print("\nDuplicate review records sample:")
    print(
        duplicate_review_ids[comparison_columns]
        .sort_values("review_id")
        .head(40)
        .to_string(index=False)
    )

    print("\nMultiple reviews per order:")
    multiple_reviews = reviews[
        reviews["order_id"].duplicated(keep=False)
    ].sort_values("order_id")

    print(f"Orders with multiple review records: {multiple_reviews['order_id'].nunique():,}")
    print(f"Records belonging to these orders: {len(multiple_reviews):,}")

    print("\nMultiple-review order sample:")
    print(
        multiple_reviews[
            [
                "order_id",
                "review_id",
                "review_score",
                "review_creation_date",
                "review_answer_timestamp",
            ]
        ]
        .head(30)
        .to_string(index=False)
    )


def analyze_item_exceptions(orders, items):
    print_section("3. ORDERS WITHOUT ITEM RECORDS")

    item_order_ids = set(items["order_id"].dropna().unique())

    missing_item_ids = set(orders["order_id"]) - item_order_ids

    missing_item_orders = orders[
        orders["order_id"].isin(missing_item_ids)
    ].copy()

    print(f"Orders without item records: {len(missing_item_ids):,}")

    print("\nStatus distribution:")
    print(
        missing_item_orders["order_status"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nStatus distribution with percentages:")
    status_distribution = (
        missing_item_orders["order_status"]
        .value_counts(dropna=False)
        .to_frame("count")
    )

    status_distribution["percentage"] = (
        status_distribution["count"]
        / len(missing_item_orders)
        * 100
    )

    print(status_distribution.round(2).to_string())


def analyze_delivery_exceptions(orders):
    print_section("4. DELIVERY TIMESTAMP EXCEPTIONS")

    timestamp_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    for column in timestamp_columns:
        orders[column] = pd.to_datetime(
            orders[column],
            errors="coerce"
        )

    delivered = orders[
        orders["order_status"] == "delivered"
    ].copy()

    print(f"Delivered status orders: {len(delivered):,}")

    print("\nMissing timestamps among delivered orders:")
    for column in timestamp_columns:
        missing_count = delivered[column].isna().sum()
        print(f"{column}: {missing_count:,}")

    print("\nTimestamp sequence violations:")

    delivery_before_purchase = (
        delivered["order_delivered_customer_date"]
        < delivered["order_purchase_timestamp"]
    )

    carrier_before_purchase = (
        delivered["order_delivered_carrier_date"]
        < delivered["order_purchase_timestamp"]
    )

    customer_before_carrier = (
        delivered["order_delivered_customer_date"]
        < delivered["order_delivered_carrier_date"]
    )

    print(
        "Customer delivery before purchase:",
        delivery_before_purchase.sum()
    )
    print(
        "Carrier handoff before purchase:",
        carrier_before_purchase.sum()
    )
    print(
        "Customer delivery before carrier handoff:",
        customer_before_carrier.sum()
    )

    print("\nSample timestamp anomaly records:")

    anomaly_mask = (
        delivery_before_purchase
        | carrier_before_purchase
        | customer_before_carrier
    )

    anomaly_records = delivered[anomaly_mask]

    print(
        anomaly_records[
            [
                "order_id",
                "order_purchase_timestamp",
                "order_delivered_carrier_date",
                "order_delivered_customer_date",
            ]
        ]
        .head(30)
        .to_string(index=False)
    )

    print("\nLate-order count reconciliation:")

    valid_delivery = delivered[
        delivered["order_delivered_customer_date"].notna()
        & delivered["order_estimated_delivery_date"].notna()
    ].copy()

    valid_delivery["delay_days"] = (
        valid_delivery["order_delivered_customer_date"]
        - valid_delivery["order_estimated_delivery_date"]
    ).dt.total_seconds() / 86400

    late_orders = valid_delivery[
        valid_delivery["delay_days"] > 0
    ]

    on_time_early = valid_delivery[
        valid_delivery["delay_days"] <= 0
    ]

    print(f"Valid delivery population: {len(valid_delivery):,}")
    print(f"Late orders (>0 days): {len(late_orders):,}")
    print(f"On-time/early orders: {len(on_time_early):,}")
    print(
        f"Late rate: "
        f"{len(late_orders) / len(valid_delivery) * 100:.2f}%"
    )

    print("\nLate order count by exact delay:")
    print(
        valid_delivery["delay_days"]
        .value_counts()
        .sort_index()
        .head(20)
        .to_string()
    )


def main():
    orders, payments, reviews, items = load_data()

    print_section("INTELLIQ — MODULE 08.2: EXCEPTION ANALYSIS")

    analyze_payment_exceptions(orders, payments, items)
    analyze_review_exceptions(reviews)
    analyze_item_exceptions(orders, items)
    analyze_delivery_exceptions(orders)


if __name__ == "__main__":
    main()
