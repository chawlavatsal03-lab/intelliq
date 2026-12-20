CREATE OR REPLACE VIEW analytics.v_customer_summary AS
SELECT
    c.customer_unique_id,
    STRING_AGG(DISTINCT c.customer_city, ', ' ORDER BY c.customer_city) AS cities,
    STRING_AGG(DISTINCT c.customer_state, ', ' ORDER BY c.customer_state) AS states,
    COUNT(DISTINCT c.customer_id) AS customer_records,
    COUNT(DISTINCT r.order_id) AS total_orders,
    SUM(r.item_sales) AS total_item_sales,
    SUM(r.freight_total) AS total_freight,
    SUM(r.order_value) AS total_order_value,
    AVG(r.order_value) AS average_order_value,
    MIN(r.purchase_timestamp) AS first_purchase,
    MAX(r.purchase_timestamp) AS latest_purchase
FROM raw.olist_customers_dataset c
JOIN analytics.v_order_revenue r
    ON c.customer_id = r.customer_id
GROUP BY c.customer_unique_id;

-- 2. Final order-level payment reconciliation.
DROP VIEW IF EXISTS analytics.v_payment_reconciliation;

CREATE VIEW analytics.v_payment_reconciliation AS
SELECT
    r.order_id,
    o.order_status,
    r.item_count,
    r.item_sales,
    r.freight_total,
    r.order_value AS expected_payment,
    r.payment_total AS recorded_payment,
    r.payment_total - r.order_value AS payment_difference,
    CASE
        WHEN r.item_count = 0 AND r.payment_records = 0
            THEN 'NO_ITEM_OR_PAYMENT_RECORDS'
        WHEN r.item_count = 0
            THEN 'NO_ITEM_RECORDS'
        WHEN r.payment_records = 0
            THEN 'NO_PAYMENT_RECORDS'
        WHEN ABS(r.payment_total - r.order_value) < 0.01
            THEN 'MATCH'
        WHEN r.payment_total > r.order_value
            THEN 'OVERPAYMENT'
        ELSE 'UNDERPAYMENT'
    END AS reconciliation_status
FROM analytics.v_order_revenue r
JOIN raw.olist_orders_dataset o
    ON r.order_id = o.order_id;
