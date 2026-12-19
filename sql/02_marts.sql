-- Analytical marts. Each table is small enough to commit to git and is what the
-- dashboard and the notebooks read.

-- One row per invoice (an order), with its customer and country.
CREATE OR REPLACE TABLE fact_orders AS
SELECT
    invoice_no,
    customer_id,
    any_value(country)                AS country,
    min(invoice_ts)                   AS order_ts,
    min(invoice_date)                 AS order_date,
    min(year_month)                   AS year_month,
    count(*)                          AS line_count,
    sum(quantity)                     AS units,
    round(sum(revenue), 2)            AS revenue
FROM stg_transactions
GROUP BY invoice_no, customer_id;

-- Monthly business KPIs.
CREATE OR REPLACE TABLE agg_monthly_kpis AS
WITH monthly AS (
    SELECT
        year_month,
        count(DISTINCT invoice_no)    AS orders,
        count(DISTINCT customer_id)   AS active_customers,
        sum(quantity)                 AS units,
        round(sum(revenue), 2)        AS revenue
    FROM stg_transactions
    GROUP BY year_month
)
SELECT
    m.year_month,
    m.orders,
    m.active_customers,
    m.units,
    m.revenue,
    round(m.revenue / m.orders, 2)              AS avg_order_value,
    round(m.revenue / m.active_customers, 2)    AS revenue_per_customer
FROM monthly m
ORDER BY m.year_month;

-- Customer-level RFM table. Snapshot date is one day after the last order so
-- that recency is measured in whole days.
CREATE OR REPLACE TABLE dim_customer AS
WITH snapshot AS (
    SELECT max(order_date) + INTERVAL 1 DAY AS snapshot_date FROM fact_orders
),
base AS (
    SELECT
        o.customer_id,
        any_value(o.country)                          AS country,
        min(o.order_date)                             AS first_order_date,
        max(o.order_date)                             AS last_order_date,
        count(DISTINCT o.invoice_no)                  AS orders,
        round(sum(o.revenue), 2)                      AS monetary,
        date_diff('day', max(o.order_date), (SELECT snapshot_date FROM snapshot)) AS recency_days
    FROM fact_orders o
    GROUP BY o.customer_id
),
scored AS (
    SELECT
        *,
        ntile(5) OVER (ORDER BY recency_days DESC)  AS r_score,
        ntile(5) OVER (ORDER BY orders)             AS f_score,
        ntile(5) OVER (ORDER BY monetary)           AS m_score
    FROM base
)
SELECT
    customer_id,
    country,
    first_order_date,
    last_order_date,
    orders,
    monetary,
    recency_days,
    r_score,
    f_score,
    m_score,
    round((r_score + f_score + m_score) / 3.0, 2) AS rfm_score,
    CASE
        WHEN r_score >= 4 AND f_score >= 4            THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3            THEN 'Loyal customers'
        WHEN r_score >= 4 AND f_score <= 2            THEN 'New customers'
        WHEN r_score = 3 AND f_score <= 2             THEN 'Potential loyalists'
        WHEN r_score = 2 AND f_score >= 3             THEN 'At risk'
        WHEN r_score <= 2 AND f_score <= 2 AND m_score >= 3 THEN 'Cannot lose them'
        WHEN r_score = 1                              THEN 'Lost'
        ELSE 'Hibernating'
    END AS segment
FROM scored;

-- Revenue and customers per country and month.
CREATE OR REPLACE TABLE agg_country_monthly AS
SELECT
    year_month,
    country,
    count(DISTINCT customer_id) AS customers,
    count(DISTINCT invoice_no)  AS orders,
    round(sum(revenue), 2)      AS revenue
FROM stg_transactions
GROUP BY year_month, country;

-- Product performance, limited to the 300 best-selling products by revenue.
CREATE OR REPLACE TABLE agg_product_monthly AS
WITH totals AS (
    SELECT
        stock_code,
        any_value(description)      AS description,
        round(sum(revenue), 2)      AS revenue,
        sum(quantity)               AS units
    FROM stg_transactions
    GROUP BY stock_code
    ORDER BY revenue DESC
    LIMIT 300
)
SELECT
    t.year_month,
    t.stock_code,
    p.description,
    t.units,
    round(t.revenue, 2) AS revenue
FROM (
    SELECT year_month, stock_code, sum(quantity) AS units, sum(revenue) AS revenue
    FROM stg_transactions
    GROUP BY year_month, stock_code
) t
JOIN totals p USING (stock_code)
ORDER BY t.year_month, revenue DESC;

-- Monthly cohort retention: cohort = month of a customer's first order.
CREATE OR REPLACE TABLE agg_cohort_retention AS
WITH first_orders AS (
    SELECT customer_id, min(year_month) AS cohort_month
    FROM fact_orders
    GROUP BY customer_id
),
activity AS (
    SELECT
        f.customer_id,
        f.cohort_month,
        o.year_month,
        date_diff('month', strptime(f.cohort_month || '-01', '%Y-%m-%d'), strptime(o.year_month || '-01', '%Y-%m-%d')) AS month_index
    FROM first_orders f
    JOIN fact_orders o USING (customer_id)
),
cohort_sizes AS (
    SELECT cohort_month, count(*) AS cohort_size
    FROM first_orders
    GROUP BY cohort_month
)
SELECT
    a.cohort_month,
    a.month_index,
    count(DISTINCT a.customer_id)  AS customers,
    c.cohort_size,
    round(100.0 * count(DISTINCT a.customer_id) / c.cohort_size, 1) AS retention_pct
FROM activity a
JOIN cohort_sizes c USING (cohort_month)
GROUP BY a.cohort_month, a.month_index, c.cohort_size
ORDER BY a.cohort_month, a.month_index;

-- Segment summary used by the dashboard's segment tab.
CREATE OR REPLACE TABLE agg_segment_summary AS
SELECT
    segment,
    count(*)                                            AS customers,
    round(sum(monetary), 2)                             AS revenue,
    round(avg(monetary), 2)                             AS avg_revenue_per_customer,
    round(avg(orders), 2)                               AS avg_orders,
    round(avg(recency_days), 1)                         AS avg_recency_days
FROM dim_customer
GROUP BY segment
ORDER BY revenue DESC;
