
from pathlib import Path
import pandas as pd


# ============================================================
# INTELLIQ — DATA INTEGRITY & RECONCILIATION AUDIT
# Module 08.1
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data" / "olist"


def load_data():
    """Load the required Olist datasets."""

    orders = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv")
    reviews = pd.read_csv(DATA_DIR / "olist_order_reviews_dataset.csv")
    payments = pd.read_csv(DATA_DIR / "olist_order_payments_dataset.csv")
    items = pd.read_csv(DATA_DIR / "olist_order_items_dataset.csv")

    return orders, reviews, payments, items


def section(title):
    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)


def audit_orders(orders):
    section("01 — ORDER INTEGRITY")

    print(f"Total order records: {len(orders):,}")
    print(f"Unique order IDs: {orders['order_id'].nunique():,}")
    print(f"Duplicate order IDs: {orders['order_id'].duplicated().sum():,}")
    print(f"Missing order IDs: {orders['order_id'].isna().sum():,}")

    print("\nOrder status distribution:")
    print(orders["order_status"].value_counts(dropna=False).to_string())

    return orders


def audit_delivery(orders):
    section("02 — DELIVERY TIMESTAMP INTEGRITY")

    date_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    for col in date_columns:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    delivered = orders[
        orders["order_status"] == "delivered"
    ].copy()

    valid_delivery_timestamp = delivered[
        delivered["order_delivered_customer_date"].notna()
    ].copy()

    missing_delivery_timestamp = delivered[
        delivered["order_delivered_customer_date"].isna()
    ].copy()

    print(f"Delivered status records: {len(delivered):,}")
    print(
        "Delivered with valid customer delivery timestamp: "
        f"{len(valid_delivery_timestamp):,}"
    )
    print(
        "Delivered with missing/invalid customer delivery timestamp: "
        f"{len(missing_delivery_timestamp):,}"
    )

    print("\nTimestamp completeness among delivered orders:")

    for col in date_columns:
        missing = delivered[col].isna().sum()
        present = delivered[col].notna().sum()

        print(
            f"{col}: present={present:,} | missing={missing:,}"
        )

    # Identify potentially impossible date sequences
    impossible_purchase_delivery = delivered[
        delivered["order_delivered_customer_date"]
        < delivered["order_purchase_timestamp"]
    ]

    impossible_carrier_delivery = delivered[
        delivered["order_delivered_customer_date"]
        < delivered["order_delivered_carrier_date"]
    ]

    impossible_purchase_carrier = delivered[
        delivered["order_delivered_carrier_date"]
        < delivered["order_purchase_timestamp"]
    ]

    print("\nDate sequence checks:")
    print(
        "Customer delivery before purchase: "
        f"{len(impossible_purchase_delivery):,}"
    )
    print(
        "Customer delivery before carrier handoff: "
        f"{len(impossible_carrier_delivery):,}"
    )
    print(
        "Carrier handoff before purchase: "
        f"{len(impossible_purchase_carrier):,}"
    )

    print("\nDelivery timestamp discrepancy records:")

    if len(missing_delivery_timestamp) > 0:
        print(
            missing_delivery_timestamp[
                ["order_id", "order_status", "order_delivered_customer_date"]
            ].head(20).to_string(index=False)
        )
    else:
        print("None")

    print("\nDelivered order population:")
    print(f"Status = delivered: {len(delivered):,}")
    print(f"Timestamp valid: {len(valid_delivery_timestamp):,}")

    # Calculate late orders using a standardized definition:
    # Actual customer delivery > estimated delivery date
    valid_delivery_timestamp = valid_delivery_timestamp[
        valid_delivery_timestamp["order_estimated_delivery_date"].notna()
    ].copy()

    valid_delivery_timestamp["delivery_delay_days"] = (
        valid_delivery_timestamp["order_delivered_customer_date"]
        - valid_delivery_timestamp["order_estimated_delivery_date"]
    ).dt.total_seconds() / 86400

    late = valid_delivery_timestamp[
        valid_delivery_timestamp["delivery_delay_days"] > 0
    ]

    on_time_or_early = valid_delivery_timestamp[
        valid_delivery_timestamp["delivery_delay_days"] <= 0
    ]

    print("\nStandardized delivery calculation:")
    print(
        "Orders with valid actual and estimated delivery timestamps: "
        f"{len(valid_delivery_timestamp):,}"
    )
    print(f"Late orders: {len(late):,}")
    print(f"On-time/early orders: {len(on_time_or_early):,}")

    if len(valid_delivery_timestamp) > 0:
        late_rate = len(late) / len(valid_delivery_timestamp) * 100
        print(f"Late rate: {late_rate:.2f}%")

    return orders, delivered, valid_delivery_timestamp


def audit_reviews(orders, reviews):
    section("03 — REVIEW INTEGRITY")

    print(f"Review records: {len(reviews):,}")
    print(f"Unique review IDs: {reviews['review_id'].nunique():,}")
    print(f"Unique orders reviewed: {reviews['order_id'].nunique():,}")

    print(
        "Duplicate review IDs: "
        f"{reviews['review_id'].duplicated().sum():,}"
    )

    print(
        "Orders with multiple review records: "
        f"{(reviews.groupby('order_id').size() > 1).sum():,}"
    )

    review_order_ids = set(reviews["order_id"].dropna())
    order_ids = set(orders["order_id"].dropna())

    reviews_without_order = review_order_ids - order_ids
    orders_without_reviews = order_ids - review_order_ids

    print(
        "Review order IDs absent from orders dataset: "
        f"{len(reviews_without_order):,}"
    )

    print(
        "Orders without review records: "
        f"{len(orders_without_reviews):,}"
    )

    # Review population among delivered orders
    delivered_ids = set(
        orders.loc[
            orders["order_status"] == "delivered",
            "order_id"
        ].dropna()
    )

    delivered_review_ids = review_order_ids & delivered_ids

    print(
        "Delivered orders with at least one review: "
        f"{len(delivered_review_ids):,}"
    )

    print(
        "Delivered orders without reviews: "
        f"{len(delivered_ids - review_order_ids):,}"
    )

    return reviews


def audit_payments(orders, payments):
    section("04 — PAYMENT INTEGRITY")

    print(f"Payment records: {len(payments):,}")
    print(f"Orders with payments: {payments['order_id'].nunique():,}")

    payment_order_ids = set(payments["order_id"].dropna())
    order_ids = set(orders["order_id"].dropna())

    orders_without_payments = order_ids - payment_order_ids
    payments_without_orders = payment_order_ids - order_ids

    print(
        "Orders without payment records: "
        f"{len(orders_without_payments):,}"
    )

    print(
        "Payment order IDs absent from orders dataset: "
        f"{len(payments_without_orders):,}"
    )

    # Aggregate payments to order-level grain
    payment_by_order = payments.groupby("order_id", as_index=False).agg(
        payment_total=("payment_value", "sum"),
        payment_records=("payment_value", "count"),
        payment_methods=("payment_type", "nunique"),
    )

    print("\nPayment aggregation:")
    print(
        f"Total payment value: R$ {payments['payment_value'].sum():,.2f}"
    )
    print(
        f"Orders with multiple payment records: "
        f"{(payment_by_order['payment_records'] > 1).sum():,}"
    )
    print(
        f"Orders with multiple payment methods: "
        f"{(payment_by_order['payment_methods'] > 1).sum():,}"
    )

    return payment_by_order


def audit_items(orders, items):
    section("05 — ORDER ITEM INTEGRITY")

    print(f"Item records: {len(items):,}")
    print(f"Unique orders with items: {items['order_id'].nunique():,}")
    print(f"Unique products: {items['product_id'].nunique():,}")
    print(f"Unique sellers: {items['seller_id'].nunique():,}")

    order_ids = set(orders["order_id"].dropna())
    item_order_ids = set(items["order_id"].dropna())

    orders_without_items = order_ids - item_order_ids
    item_orders_without_orders = item_order_ids - order_ids

    print(
        "Orders without item records: "
        f"{len(orders_without_items):,}"
    )

    print(
        "Item order IDs absent from orders dataset: "
        f"{len(item_orders_without_orders):,}"
    )

    item_by_order = items.groupby("order_id", as_index=False).agg(
        item_count=("order_item_id", "count"),
        item_sales=("price", "sum"),
        freight_total=("freight_value", "sum"),
    )

    print("\nItem aggregation:")
    print(f"Total item sales: R$ {items['price'].sum():,.2f}")
    print(f"Total freight: R$ {items['freight_value'].sum():,.2f}")
    print(
        "Orders with multiple items: "
        f"{(item_by_order['item_count'] > 1).sum():,}"
    )

    return item_by_order


def reconcile_payment_and_items(payment_by_order, item_by_order):
    section("06 — PAYMENT VS ITEM + FREIGHT RECONCILIATION")

    reconciliation = payment_by_order.merge(
        item_by_order,
        on="order_id",
        how="outer",
    )

    reconciliation["payment_total"] = (
        reconciliation["payment_total"].fillna(0)
    )

    reconciliation["item_sales"] = (
        reconciliation["item_sales"].fillna(0)
    )

    reconciliation["freight_total"] = (
        reconciliation["freight_total"].fillna(0)
    )

    reconciliation["expected_item_plus_freight"] = (
        reconciliation["item_sales"]
        + reconciliation["freight_total"]
    )

    reconciliation["difference"] = (
        reconciliation["payment_total"]
        - reconciliation["expected_item_plus_freight"]
    )

    reconciliation["absolute_difference"] = (
        reconciliation["difference"].abs()
    )

    tolerance = 0.01

    exact_matches = reconciliation[
        reconciliation["absolute_difference"] <= tolerance
    ]

    mismatches = reconciliation[
        reconciliation["absolute_difference"] > tolerance
    ]

    payment_only = reconciliation[
        (reconciliation["item_sales"] == 0)
        & (reconciliation["payment_total"] > 0)
    ]

    items_only = reconciliation[
        (reconciliation["payment_total"] == 0)
        & (reconciliation["item_sales"] > 0)
    ]

    print(f"Orders reconciled: {len(reconciliation):,}")
    print(f"Matching orders (±R$0.01): {len(exact_matches):,}")
    print(f"Mismatched orders: {len(mismatches):,}")
    print(f"Payment-only orders: {len(payment_only):,}")
    print(f"Item-only orders: {len(items_only):,}")

    print("\nAggregate totals:")
    print(
        f"Payments: R$ {reconciliation['payment_total'].sum():,.2f}"
    )
    print(
        f"Item sales: R$ {reconciliation['item_sales'].sum():,.2f}"
    )
    print(
        f"Freight: R$ {reconciliation['freight_total'].sum():,.2f}"
    )
    print(
        "Items + freight: "
        f"R$ {reconciliation['expected_item_plus_freight'].sum():,.2f}"
    )
    print(
        "Aggregate difference: "
        f"R$ {reconciliation['difference'].sum():,.2f}"
    )

    print("\nLargest order-level differences:")

    if len(mismatches) > 0:
        print(
            mismatches.sort_values(
                "absolute_difference",
                ascending=False
            )[
                [
                    "order_id",
                    "payment_total",
                    "item_sales",
                    "freight_total",
                    "difference",
                    "payment_records",
                ]
            ].head(20).to_string(index=False)
        )
    else:
        print("None")

    return reconciliation


def audit_cross_module_population(orders):
    section("07 — CROSS-MODULE POPULATION RECONCILIATION")

    orders = orders.copy()

    for col in [
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    delivered_status = orders[
        orders["order_status"] == "delivered"
    ]

    delivered_with_actual = delivered_status[
        delivered_status["order_delivered_customer_date"].notna()
    ]

    delivered_with_both_dates = delivered_status[
        delivered_status["order_delivered_customer_date"].notna()
        & delivered_status["order_estimated_delivery_date"].notna()
    ]

    print("Population comparison:")
    print(f"All orders: {len(orders):,}")
    print(f"Delivered status: {len(delivered_status):,}")
    print(
        "Delivered + actual timestamp: "
        f"{len(delivered_with_actual):,}"
    )
    print(
        "Delivered + actual + estimated timestamps: "
        f"{len(delivered_with_both_dates):,}"
    )

    print("\nPreviously reported populations:")
    print("Delivery Analyzer: 96,476")
    print("Cross-Domain Analyzer: 96,470")
    print("Previously reported difference: 6")

    print("\nCurrent population checks:")
    print(
        "Delivered + actual timestamp: "
        f"{len(delivered_with_actual):,}"
    )
    print(
        "Delivered + both timestamps: "
        f"{len(delivered_with_both_dates):,}"
    )

    print("\nInterpretation:")
    print(
        "This audit establishes population counts using the raw dataset. "
        "It does not assume that previously reported module counts are "
        "identical until their filtering logic is verified."
    )


def run_audit():
    section("INTELLIQ — MODULE 08.1 DATA RECONCILIATION AUDIT")

    orders, reviews, payments, items = load_data()

    audit_orders(orders)

    orders, delivered, valid_delivery = audit_delivery(orders)

    audit_reviews(orders, reviews)

    payment_by_order = audit_payments(orders, payments)

    item_by_order = audit_items(orders, items)

    reconcile_payment_and_items(
        payment_by_order,
        item_by_order
    )

    audit_cross_module_population(orders)

    section("AUDIT COMPLETE")

    print("All diagnostic checks have completed.")
    print("No source data or previous analysis modules were modified.")
    print("Review the output for discrepancies before making corrections.")


if __name__ == "__main__":
    run_audit()
