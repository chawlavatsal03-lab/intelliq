
"""INTELLIQ — Multi-Sector Intelligence & Analytics Dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

from intelliq.database.connection import get_engine


# ---------------------------------------------------------
# APPLICATION CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="INTELLIQ | Analytics Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

APP_VERSION = "1.0.0"

st.title("INTELLIQ")
st.caption("Multi-Sector Intelligence & Analytics Platform")
st.divider()


# ---------------------------------------------------------
# DATABASE ACCESS
# ---------------------------------------------------------

@st.cache_data(ttl=300)
def fetch_data(query: str) -> pd.DataFrame:
    """Execute an analytics query against PostgreSQL."""
    engine = get_engine()

    try:
        with engine.connect() as connection:
            return pd.read_sql_query(text(query), connection)
    finally:
        engine.dispose()


@st.cache_data(ttl=300)
def load_dashboard_data() -> dict[str, pd.DataFrame]:
    """Load datasets required by the dashboard."""

    return {
        "overview": fetch_data("""
            SELECT
                COUNT(*) AS total_orders,
                COUNT(*) FILTER (
                    WHERE order_status = 'delivered'
                ) AS delivered_orders,
                SUM(item_sales) AS item_sales,
                SUM(freight_total) AS freight,
                SUM(order_value) AS order_value,
                AVG(order_value) AS average_order_value
            FROM analytics.v_order_revenue
        """),

        "sales": fetch_data("""
            SELECT
                category_name,
                item_count,
                order_count,
                item_sales,
                freight_total,
                gross_item_value
            FROM analytics.v_category_revenue
            ORDER BY item_sales DESC
        """),

        "customers": fetch_data("""
            SELECT
                customer_unique_id,
                cities,
                states,
                total_orders,
                total_item_sales,
                total_order_value,
                average_order_value
            FROM analytics.v_customer_summary
        """),

        "delivery": fetch_data("""
            SELECT
                order_status,
                actual_delivery_days,
                estimated_delivery_days,
                is_late
            FROM analytics.v_delivery_performance
        """),

        "reconciliation": fetch_data("""
            SELECT
                reconciliation_status,
                order_status,
                item_count,
                payment_difference,
                expected_payment,
                recorded_payment
            FROM analytics.v_payment_reconciliation
        """),

        "monthly": fetch_data("""
            SELECT
                DATE_TRUNC('month', purchase_timestamp)::date AS month,
                COUNT(*) AS orders,
                SUM(order_value) AS revenue
            FROM analytics.v_order_revenue
            WHERE purchase_timestamp IS NOT NULL
            GROUP BY 1
            ORDER BY 1
        """),
    }


# ---------------------------------------------------------
# LOAD APPLICATION DATA
# ---------------------------------------------------------

try:
    data = load_dashboard_data()

except Exception:
    st.error(
        "Unable to connect to the INTELLIQ database "
        "or load the required analytics views."
    )
    st.info(
        "Check that PostgreSQL is running, the project .env "
        "contains a valid DATABASE_URL, and the analytics "
        "SQL views have been created."
    )
    st.stop()


overview = data["overview"].iloc[0]
sales = data["sales"]
customers = data["customers"]
delivery = data["delivery"]
reconciliation = data["reconciliation"]
monthly = data["monthly"]


# ---------------------------------------------------------
# SIDEBAR NAVIGATION
# ---------------------------------------------------------

with st.sidebar:
    st.header("Navigation")

    section = st.radio(
        "Select intelligence module",
        [
            "Executive Overview",
            "Sales & Category",
            "Customer Intelligence",
            "Delivery & Logistics",
            "Financial Reconciliation",
        ],
    )

    st.divider()
    st.caption(f"INTELLIQ | Version {APP_VERSION}")
    st.caption("Data source: PostgreSQL")
    st.caption("Demonstration dataset: Olist")


# =========================================================
# MODULE 1 — EXECUTIVE OVERVIEW
# =========================================================

if section == "Executive Overview":

    st.header("Executive Overview")
    st.caption(
        "Business performance across the Olist demonstration dataset."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Orders",
        f"{int(overview.total_orders):,}",
    )

    col2.metric(
        "Delivered Orders",
        f"{int(overview.delivered_orders):,}",
    )

    col3.metric(
        "Item Sales",
        f"R$ {overview.item_sales:,.0f}",
    )

    col4.metric(
        "Average Order Value",
        f"R$ {overview.average_order_value:,.2f}",
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Freight Revenue",
        f"R$ {overview.freight:,.0f}",
    )

    col2.metric(
        "Total Order Value",
        f"R$ {overview.order_value:,.0f}",
    )

    st.subheader("Monthly Revenue Trend")

    if not monthly.empty:

        fig = px.line(
            monthly,
            x="month",
            y="revenue",
            markers=True,
            labels={
                "month": "Month",
                "revenue": "Revenue (R$)",
            },
        )

        fig.update_layout(
            height=380,
            hovermode="x unified",
        )

        st.plotly_chart(fig, width="stretch")

        fig_orders = px.bar(
            monthly,
            x="month",
            y="orders",
            labels={
                "month": "Month",
                "orders": "Orders",
            },
        )

        fig_orders.update_layout(height=320)

        st.plotly_chart(fig_orders, width="stretch")


# =========================================================
# MODULE 2 — SALES & CATEGORY INTELLIGENCE
# =========================================================

elif section == "Sales & Category":

    st.header("Sales & Category Intelligence")
    st.caption(
        "Product category performance and revenue concentration."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Product Categories",
        f"{len(sales):,}",
    )

    col2.metric(
        "Total Item Sales",
        f"R$ {sales.item_sales.sum():,.2f}",
    )

    if not sales.empty:

        fig = px.bar(
            sales.head(15).sort_values("item_sales"),
            x="item_sales",
            y="category_name",
            orientation="h",
            labels={
                "item_sales": "Item Sales (R$)",
                "category_name": "Category",
            },
        )

        fig.update_layout(height=550)

        st.plotly_chart(fig, width="stretch")

    st.subheader("Category Performance")

    st.dataframe(
        sales,
        width="stretch",
        hide_index=True,
    )


# =========================================================
# MODULE 3 — CUSTOMER INTELLIGENCE
# =========================================================

elif section == "Customer Intelligence":

    st.header("Customer Intelligence")

    total_customers = len(customers)

    repeat_customers = int(
        customers["total_orders"].gt(1).sum()
    )

    repeat_rate = (
        100 * repeat_customers / total_customers
        if total_customers
        else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Unique Customers",
        f"{total_customers:,}",
    )

    col2.metric(
        "Repeat Customers",
        f"{repeat_customers:,}",
    )

    col3.metric(
        "Repeat Customer Rate",
        f"{repeat_rate:.2f}%",
    )

    if not customers.empty:

        fig = px.histogram(
            customers,
            x="total_orders",
            nbins=30,
            labels={
                "total_orders": "Orders per Customer",
            },
        )

        fig.update_layout(height=380)

        st.plotly_chart(fig, width="stretch")

        st.subheader("Highest-Value Customers")

        st.dataframe(
            customers.sort_values(
                "total_order_value",
                ascending=False,
            ).head(20),
            width="stretch",
            hide_index=True,
        )


# =========================================================
# MODULE 4 — DELIVERY & LOGISTICS
# =========================================================

elif section == "Delivery & Logistics":

    st.header("Delivery & Logistics Intelligence")

    delivered = delivery[
        delivery["order_status"].eq("delivered")
    ]

    late = delivered[
        delivered["is_late"].eq(True)
    ]

    late_rate = (
        100 * len(late) / len(delivered)
        if len(delivered)
        else 0
    )

    valid_days = delivered[
        "actual_delivery_days"
    ].dropna()

    avg_days = (
        valid_days.mean()
        if not valid_days.empty
        else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Delivered Orders",
        f"{len(delivered):,}",
    )

    col2.metric(
        "Late Deliveries",
        f"{len(late):,}",
    )

    col3.metric(
        "Late Delivery Rate",
        f"{late_rate:.2f}%",
    )

    st.metric(
        "Average Actual Delivery Time",
        f"{avg_days:.2f} days",
    )

    valid_delivery_data = delivered.dropna(
        subset=["actual_delivery_days"]
    )

    if not valid_delivery_data.empty:

        fig = px.histogram(
            valid_delivery_data,
            x="actual_delivery_days",
            nbins=40,
            labels={
                "actual_delivery_days": "Delivery Time (Days)",
            },
        )

        fig.update_layout(height=400)

        st.plotly_chart(fig, width="stretch")


# =========================================================
# MODULE 5 — FINANCIAL RECONCILIATION
# =========================================================

elif section == "Financial Reconciliation":

    st.header("Financial Reconciliation")

    st.caption(
        "Payment integrity and source-data completeness assessment."
    )

    status_counts = (
        reconciliation["reconciliation_status"]
        .value_counts()
        .rename_axis("status")
        .reset_index(name="orders")
    )

    # Genuine financial mismatches
    financial_statuses = [
        "OVERPAYMENT",
        "UNDERPAYMENT",
    ]

    financial_mismatches = reconciliation[
        reconciliation["reconciliation_status"].isin(
            financial_statuses
        )
    ].copy()

    # Missing source-record exceptions
    data_exceptions = reconciliation[
        reconciliation["reconciliation_status"].isin(
            [
                "NO_ITEM_RECORDS",
                "NO_PAYMENT_RECORDS",
                "NO_ITEM_OR_PAYMENT_RECORDS",
            ]
        )
    ].copy()

    matched_count = int(
        reconciliation["reconciliation_status"]
        .eq("MATCH")
        .sum()
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Orders Reviewed",
        f"{len(reconciliation):,}",
    )

    col2.metric(
        "Matched Orders",
        f"{matched_count:,}",
    )

    col3.metric(
        "Financial Mismatches",
        f"{len(financial_mismatches):,}",
    )

    col4.metric(
        "Data Completeness Exceptions",
        f"{len(data_exceptions):,}",
    )

    if not status_counts.empty:

        fig = px.pie(
            status_counts,
            names="status",
            values="orders",
            title="Reconciliation Status Distribution",
            hole=0.4,
        )

        fig.update_layout(height=400)

        st.plotly_chart(fig, width="stretch")

    net_difference = financial_mismatches[
        "payment_difference"
    ].sum()

    st.metric(
        "Net Difference Across Financial Mismatches",
        f"R$ {net_difference:,.2f}",
    )

    st.subheader("Financial Mismatches")

    st.caption(
        "Orders with item records and payment records, "
        "but unequal values."
    )

    st.dataframe(
        financial_mismatches.sort_values(
            "payment_difference",
            key=lambda values: values.abs(),
            ascending=False,
        ).head(100),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Data Completeness Exceptions")

    st.caption(
        "Orders requiring source-record investigation, "
        "not automatic financial classification."
    )

    st.dataframe(
        data_exceptions.sort_values(
            "recorded_payment",
            ascending=False,
        ).head(100),
        width="stretch",
        hide_index=True,
    )
