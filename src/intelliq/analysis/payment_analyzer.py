
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data" / "olist"

PAYMENTS_FILE = DATA_DIR / "olist_order_payments_dataset.csv"
ORDERS_FILE = DATA_DIR / "olist_orders_dataset.csv"


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

def load_data():
    payments = pd.read_csv(PAYMENTS_FILE)
    orders = pd.read_csv(ORDERS_FILE)

    return payments, orders


# --------------------------------------------------
# PAYMENT ANALYZER
# --------------------------------------------------

def analyze_payments():

    payments, orders = load_data()

    print("=" * 70)
    print("INTELLIQ | MODULE 07: PAYMENTS & FINANCIAL ANALYTICS")
    print("=" * 70)

    # --------------------------------------------------
    # 1. DATA OVERVIEW
    # --------------------------------------------------

    total_payment_records = len(payments)
    unique_payment_orders = payments["order_id"].nunique()
    total_payment_value = payments["payment_value"].sum()

    avg_transaction_value = payments["payment_value"].mean()
    median_transaction_value = payments["payment_value"].median()

    avg_payment_records_per_order = (
        total_payment_records / unique_payment_orders
        if unique_payment_orders > 0
        else 0
    )

    print("\n[1] PAYMENT DATA OVERVIEW")
    print("-" * 70)

    print(f"Total payment records: {total_payment_records:,}")
    print(f"Orders with payment records: {unique_payment_orders:,}")
    print(f"Total payment value: R$ {total_payment_value:,.2f}")
    print(f"Average payment transaction: R$ {avg_transaction_value:,.2f}")
    print(f"Median payment transaction: R$ {median_transaction_value:,.2f}")
    print(
        f"Payment records per paid order: "
        f"{avg_payment_records_per_order:.2f}"
    )

    # --------------------------------------------------
    # 2. PAYMENT METHOD DISTRIBUTION
    # --------------------------------------------------

    payment_method_summary = (
        payments.groupby("payment_type")
        .agg(
            transactions=("payment_type", "count"),
            total_value=("payment_value", "sum"),
            average_value=("payment_value", "mean"),
            median_value=("payment_value", "median"),
            unique_orders=("order_id", "nunique"),
        )
        .sort_values("total_value", ascending=False)
    )

    payment_method_summary["transaction_share_pct"] = (
        payment_method_summary["transactions"]
        / total_payment_records
        * 100
    )

    payment_method_summary["value_share_pct"] = (
        payment_method_summary["total_value"]
        / total_payment_value
        * 100
    )

    print("\n[2] PAYMENT METHOD DISTRIBUTION")
    print("-" * 70)

    print(payment_method_summary.round(2).to_string())

    # --------------------------------------------------
    # 3. PAYMENT METHOD: ORDER VS TRANSACTION
    # --------------------------------------------------

    payment_method_order_count = (
        payments.groupby("payment_type")["order_id"]
        .nunique()
        .sort_values(ascending=False)
    )

    print("\n[3] ORDERS USING EACH PAYMENT METHOD")
    print("-" * 70)

    print(payment_method_order_count.to_string())

    # --------------------------------------------------
    # 4. INSTALLMENT ANALYSIS
    # --------------------------------------------------

    installment_distribution = (
        payments.groupby("payment_installments")
        .agg(
            transactions=("payment_installments", "count"),
            total_value=("payment_value", "sum"),
            average_payment=("payment_value", "mean"),
            unique_orders=("order_id", "nunique"),
        )
        .sort_index()
    )

    installment_distribution["transaction_share_pct"] = (
        installment_distribution["transactions"]
        / total_payment_records
        * 100
    )

    print("\n[4] INSTALLMENT DISTRIBUTION")
    print("-" * 70)

    print(installment_distribution.round(2).to_string())

    # --------------------------------------------------
    # 5. INSTALLMENT SUMMARY
    # --------------------------------------------------

    avg_installments = payments["payment_installments"].mean()
    median_installments = payments["payment_installments"].median()

    installment_orders = payments[
        payments["payment_installments"] > 1
    ]["order_id"].nunique()

    single_installment_orders = payments[
        payments["payment_installments"] == 1
    ]["order_id"].nunique()

    multi_installment_orders = payments[
        payments["payment_installments"] > 1
    ]["order_id"].nunique()

    zero_installment_records = payments[
        payments["payment_installments"] == 0
    ].shape[0]

    print("\n[5] INSTALLMENT SUMMARY")
    print("-" * 70)

    print(f"Average installments per payment record: {avg_installments:.2f}")
    print(f"Median installments per payment record: {median_installments:.2f}")
    print(f"Orders with installment payments: {installment_orders:,}")
    print(f"Orders with single installment: {single_installment_orders:,}")
    print(f"Orders with multiple installments: {multi_installment_orders:,}")
    print(f"Payment records with zero installments: {zero_installment_records:,}")

    # --------------------------------------------------
    # 6. PAYMENT VALUE VS INSTALLMENTS
    # --------------------------------------------------

    installment_value_analysis = (
        payments.groupby("payment_installments")
        .agg(
            average_payment_value=("payment_value", "mean"),
            median_payment_value=("payment_value", "median"),
            total_payment_value=("payment_value", "sum"),
            transactions=("payment_value", "count"),
        )
        .sort_index()
    )

    print("\n[6] PAYMENT VALUE VS INSTALLMENTS")
    print("-" * 70)

    print(installment_value_analysis.round(2).to_string())

    # --------------------------------------------------
    # 7. SPLIT PAYMENT ANALYSIS
    # --------------------------------------------------

    order_payment_summary = (
        payments.groupby("order_id")
        .agg(
            payment_records=("payment_sequential", "count"),
            payment_methods=("payment_type", "nunique"),
            total_paid=("payment_value", "sum"),
            max_installments=("payment_installments", "max"),
        )
    )

    split_payment_orders = order_payment_summary[
        order_payment_summary["payment_records"] > 1
    ]

    multiple_method_orders = order_payment_summary[
        order_payment_summary["payment_methods"] > 1
    ]

    single_payment_orders = order_payment_summary[
        order_payment_summary["payment_records"] == 1
    ]

    print("\n[7] SPLIT PAYMENT ANALYSIS")
    print("-" * 70)

    print(
        f"Orders with multiple payment records: "
        f"{len(split_payment_orders):,}"
    )

    print(
        f"Orders with multiple payment methods: "
        f"{len(multiple_method_orders):,}"
    )

    print(
        f"Orders with a single payment record: "
        f"{len(single_payment_orders):,}"
    )

    print(
        f"Percentage of paid orders with multiple records: "
        f"{len(split_payment_orders) / unique_payment_orders * 100:.2f}%"
    )

    print(
        f"Percentage of paid orders with multiple methods: "
        f"{len(multiple_method_orders) / unique_payment_orders * 100:.2f}%"
    )

    # --------------------------------------------------
    # 8. ORDER PAYMENT VALUE DISTRIBUTION
    # --------------------------------------------------

    order_value_distribution = (
        order_payment_summary["total_paid"]
        .describe(percentiles=[0.25, 0.50, 0.75, 0.90, 0.95, 0.99])
    )

    print("\n[8] ORDER PAYMENT VALUE DISTRIBUTION")
    print("-" * 70)

    print(order_value_distribution.round(2).to_string())

    # --------------------------------------------------
    # 9. PAYMENT VALUE BANDS
    # --------------------------------------------------

    payment_bins = [
        0,
        50,
        100,
        250,
        500,
        1000,
        float("inf"),
    ]

    payment_labels = [
        "R$ 0-50",
        "R$ 50-100",
        "R$ 100-250",
        "R$ 250-500",
        "R$ 500-1,000",
        "R$ 1,000+",
    ]

    order_payment_summary["payment_value_band"] = pd.cut(
        order_payment_summary["total_paid"],
        bins=payment_bins,
        labels=payment_labels,
        include_lowest=True,
    )

    payment_value_bands = (
        order_payment_summary.groupby(
            "payment_value_band",
            observed=False
        )
        .agg(
            orders=("total_paid", "count"),
            total_value=("total_paid", "sum"),
            average_order_value=("total_paid", "mean"),
        )
    )

    payment_value_bands["order_share_pct"] = (
        payment_value_bands["orders"]
        / len(order_payment_summary)
        * 100
    )

    print("\n[9] ORDER VALUE BANDS")
    print("-" * 70)

    print(payment_value_bands.round(2).to_string())

    # --------------------------------------------------
    # 10. PAYMENT METHOD BY ORDER VALUE
    # --------------------------------------------------

    method_order_value = (
        payments.groupby("payment_type")
        .agg(
            average_transaction_value=("payment_value", "mean"),
            median_transaction_value=("payment_value", "median"),
            total_payment_value=("payment_value", "sum"),
            transaction_count=("payment_value", "count"),
        )
        .sort_values("average_transaction_value", ascending=False)
    )

    print("\n[10] PAYMENT METHOD VS TRANSACTION VALUE")
    print("-" * 70)

    print(method_order_value.round(2).to_string())

    # --------------------------------------------------
    # 11. PAYMENT RECONCILIATION
    # --------------------------------------------------

    orders_without_payment = (
        set(orders["order_id"])
        - set(payments["order_id"])
    )

    payment_orders_not_in_orders = (
        set(payments["order_id"])
        - set(orders["order_id"])
    )

    print("\n[11] PAYMENT RECONCILIATION")
    print("-" * 70)

    print(f"Orders in orders dataset: {orders['order_id'].nunique():,}")
    print(f"Orders with payment records: {unique_payment_orders:,}")
    print(f"Orders without payment records: {len(orders_without_payment):,}")
    print(
        f"Payment orders absent from orders dataset: "
        f"{len(payment_orders_not_in_orders):,}"
    )

    # --------------------------------------------------
    # 12. KEY FINDINGS
    # --------------------------------------------------

    highest_value_method = payment_method_summary["total_value"].idxmax()
    highest_transaction_method = payment_method_summary["transactions"].idxmax()
    highest_average_method = payment_method_summary["average_value"].idxmax()

    print("\n[12] AUTOMATED KEY FINDINGS")
    print("-" * 70)

    print(
        f"Highest payment value contribution: "
        f"{highest_value_method}"
    )

    print(
        f"Most frequently used payment method: "
        f"{highest_transaction_method}"
    )

    print(
        f"Highest average transaction value: "
        f"{highest_average_method}"
    )

    print(
        f"Overall average payment transaction: "
        f"R$ {avg_transaction_value:,.2f}"
    )

    print(
        f"Average order payment value: "
        f"R$ {order_payment_summary['total_paid'].mean():,.2f}"
    )

    print(
        f"Median order payment value: "
        f"R$ {order_payment_summary['total_paid'].median():,.2f}"
    )

    print("\n" + "=" * 70)
    print("MODULE 07 ANALYSIS COMPLETE")
    print("=" * 70)


# --------------------------------------------------
# EXECUTION
# --------------------------------------------------

if __name__ == "__main__":
    analyze_payments()
