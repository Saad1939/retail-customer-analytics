"""Build the DuckDB warehouse from the cleaned parquet file.

The SQL lives in sql/ so the logic is readable without Python. This script only
runs the files in order and exports the small marts to parquet, which is what
the dashboard and notebooks read (and what is committed to git).
"""

import duckdb

from config import DATA_MARTS, DB_PATH, SQL_DIR

SQL_FILES = ["01_staging.sql", "02_marts.sql"]

MARTS = [
    "fact_orders",
    "agg_monthly_kpis",
    "dim_customer",
    "agg_country_monthly",
    "agg_product_monthly",
    "agg_cohort_retention",
    "agg_segment_summary",
]


def main() -> None:
    con = duckdb.connect(str(DB_PATH))
    con.execute("SET TimeZone='UTC'")

    for name in SQL_FILES:
        path = SQL_DIR / name
        print(f"Running {name} ...")
        con.execute(path.read_text(encoding="utf-8"))

    for mart in MARTS:
        target = DATA_MARTS / f"{mart}.parquet"
        con.execute(f"COPY (SELECT * FROM {mart}) TO '{target}' (FORMAT PARQUET)")
        rows = con.execute(f"SELECT count(*) FROM {mart}").fetchone()[0]
        print(f"  {mart:<24} {rows:>8,} rows -> {target.name}")

    con.close()
    print(f"Warehouse written to {DB_PATH}")


if __name__ == "__main__":
    main()
