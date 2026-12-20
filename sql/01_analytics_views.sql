CREATE SCHEMA IF NOT EXISTS analytics;

-- 1. Order-level revenue: aggregate items and payments separately.
CREATE OR REPLACE VIEW analytics.v_order_revenue AS
WITH item_totals AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(price) AS item_sales,
        SUM(freight_value) AS freight_total
    FROM raw.olist_order_items_dataset
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(payment_value) AS payment_total,
        COUNT(*) AS payment_records
    FROM raw.olist_order_payments_dataset
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    NULLIF(o.order_purchase_timestamp, '')::timestamp AS purchase_timestamp,
    COALESCE(i.item_count, 0) AS item_count,
    COALESCE(i.item_sales, 0) AS item_sales,
    COALESCE(i.freight_total, 0) AS freight_total,
    COALESCE(i.item_sales, 0) + COALESCE(i.freight_total, 0) AS order_value,
    COALESCE(p.payment_total, 0) AS payment_total,
    COALESCE(p.payment_records, 0) AS payment_records
FROM raw.olist_orders_dataset o
LEFT JOIN item_totals i ON o.order_id = i.order_id
LEFT JOIN payment_totals p ON o.order_id = p.order_id;


-- 2. Delivery performance.
CREATE OR REPLACE VIEW analytics.v_delivery_performance AS
SELECT
    order_id,
    customer_id,
    order_status,
    NULLIF(order_purchase_timestamp, '')::timestamp AS purchase_timestamp,
    NULLIF(order_delivered_carrier_date, '')::timestamp AS carrier_timestamp,
    NULLIF(order_delivered_customer_date, '')::timestamp AS delivered_timestamp,
    NULLIF(order_estimated_delivery_date, '')::timestamp AS estimated_timestamp,
    EXTRACT(
        EPOCH FROM (
            NULLIF(order_delivered_customer_date, '')::timestamp
            - NULLIF(order_purchase_timestamp, '')::timestamp
        )
    ) / 86400.0 AS actual_delivery_days,
    EXTRACT(
        EPOCH FROM (
            NULLIF(order_estimated_delivery_date, '')::timestamp
            - NULLIF(order_purchase_timestamp, '')::timestamp
        )
    ) / 86400.0 AS estimated_delivery_days,
    CASE
        WHEN order_delivered_customer_date = ''
          OR order_delivered_customer_date IS NULL THEN NULL
        WHEN NULLIF(order_delivered_customer_date, '')::timestamp
             > NULLIF(order_estimated_delivery_date, '')::timestamp
        THEN TRUE
        ELSE FALSE
    END AS is_late
FROM raw.olist_orders_dataset;


-- 3. Customer-level summary.
CREATE OR REPLACE VIEW analytics.v_customer_summary AS
SELECT
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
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
GROUP BY
    c.customer_unique_id,
    c.customer_city,
    c.customer_state;


-- 4. Category-level revenue.
CREATE OR REPLACE VIEW analytics.v_category_revenue AS
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name)
        AS category_name,
    COUNT(*) AS item_count,
    COUNT(DISTINCT oi.order_id) AS order_count,
    SUM(oi.price) AS item_sales,
    SUM(oi.freight_value) AS freight_total,
    SUM(oi.price + oi.freight_value) AS gross_item_value,
    AVG(oi.price) AS average_item_price
FROM raw.olist_order_items_dataset oi
JOIN raw.olist_products_dataset p
    ON oi.product_id = p.product_id
LEFT JOIN raw.product_category_name_translation t
    ON p.product_category_name = t.product_category_name
GROUP BY
    COALESCE(t.product_category_name_english, p.product_category_name);


-- 5. Payment reconciliation at order level.
CREATE OR REPLACE VIEW analytics.v_payment_reconciliation AS
SELECT
    order_id,
    item_sales,
    freight_total,
    order_value AS expected_payment,
    payment_total AS recorded_payment,
    payment_total - order_value AS payment_difference,
    CASE
        WHEN ABS(payment_total - order_value) < 0.01 THEN 'MATCH'
        WHEN payment_total > order_value THEN 'OVERPAYMENT'
        WHEN payment_total < order_value THEN 'UNDERPAYMENT'
        ELSE 'REVIEW'
    END AS reconciliation_status
FROM analytics.v_order_revenue;
