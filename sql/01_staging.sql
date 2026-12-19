-- Staging: one clean transaction line per row, read straight from parquet.
CREATE OR REPLACE VIEW stg_transactions AS
SELECT
    invoice_no,
    customer_id,
    stock_code,
    description,
    quantity,
    unit_price,
    revenue,
    invoice_ts,
    invoice_date,
    year_month,
    weekday,
    hour,
    country
FROM read_parquet('data/processed/transactions.parquet');
