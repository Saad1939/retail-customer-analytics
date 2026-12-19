"""Compute the headline findings and write reports/findings.md + figures.

Every number in the project README comes from this script, so the report can be
regenerated after a data refresh instead of being typed by hand.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import DATA_MARTS, REPORTS_DIR

FIGURES = REPORTS_DIR / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

PLOT_COLOUR = "#1f4e5f"
ACCENT = "#d98c3f"


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(DATA_MARTS / f"{name}.parquet")


def main() -> None:
    orders = load("fact_orders")
    monthly = load("agg_monthly_kpis")
    customers = load("dim_customer")
    segments = load("agg_segment_summary")
    countries = load("agg_country_monthly")
    products = load("agg_product_monthly")
    cohorts = load("agg_cohort_retention")

    total_revenue = orders["revenue"].sum()
    total_orders = orders["invoice_no"].nunique()
    total_customers = customers["customer_id"].nunique()
    aov = total_revenue / total_orders
    repeat_customers = (customers["orders"] >= 2).sum()
    repeat_rate = 100 * repeat_customers / total_customers
    repeat_revenue_share = 100 * customers.loc[customers["orders"] >= 2, "monetary"].sum() / total_revenue

    # Revenue concentration: share of revenue from the top 20% of customers.
    ranked = customers.sort_values("monetary", ascending=False).reset_index(drop=True)
    top20_cut = int(len(ranked) * 0.2)
    top20_share = 100 * ranked.loc[:top20_cut - 1, "monetary"].sum() / total_revenue

    best_month = monthly.loc[monthly["revenue"].idxmax()]
    worst_month = monthly.loc[monthly["revenue"].idxmin()]

    uk_share = 100 * countries.loc[countries["country"] == "United Kingdom", "revenue"].sum() / total_revenue
    non_uk = (
        countries.loc[countries["country"] != "United Kingdom"]
        .groupby("country")["revenue"].sum()
        .sort_values(ascending=False)
    )

    top_products = (
        products.groupby(["stock_code", "description"])["revenue"].sum().sort_values(ascending=False).head(10)
    )
    product_totals = products.groupby("stock_code")["revenue"].sum().sort_values(ascending=False)
    top20_product_share = 100 * product_totals.head(20).sum() / total_revenue

    # Weighted retention at a given month after the first order. Cohorts are
    # weighted by their size, which is why the series is not perfectly smooth.
    def retention_at(index: int) -> float:
        rows = cohorts[cohorts["month_index"] == index]
        return 100 * rows["customers"].sum() / rows["cohort_size"].sum()

    months_1_to_12 = [retention_at(i) for i in range(1, 13)]
    retention_band = f"{min(months_1_to_12):.0f}-{max(months_1_to_12):.0f}%"

    # Charts ---------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 4.2))
    months = pd.to_datetime(monthly["year_month"] + "-01")
    ax.plot(months, monthly["revenue"] / 1000, marker="o", color=PLOT_COLOUR, linewidth=2)
    ax.set_title("Monthly revenue (GBP thousands)")
    ax.set_ylabel("Revenue (GBP 000s)")
    ax.grid(alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(FIGURES / "monthly_revenue.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.2))
    order = segments.sort_values("revenue", ascending=True)
    ax.barh(order["segment"], order["revenue"] / 1000, color=PLOT_COLOUR)
    ax.set_title("Revenue by RFM segment (GBP thousands)")
    ax.set_xlabel("Revenue (GBP 000s)")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES / "segment_revenue.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4.6))
    pivot = cohorts.pivot(index="cohort_month", columns="month_index", values="retention_pct")
    im = ax.imshow(pivot.values, aspect="auto", cmap="Blues", vmin=0, vmax=100)
    ax.set_xticks(range(pivot.shape[1]), pivot.columns)
    ax.set_yticks(range(pivot.shape[0]), pivot.index)
    ax.set_xlabel("Months since first order")
    ax.set_title("Cohort retention (% of cohort still buying)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(FIGURES / "cohort_retention.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.2))
    pareto = (ranked["monetary"].cumsum() / total_revenue * 100).reset_index(drop=True)
    share_of_customers = [100 * (i + 1) / len(ranked) for i in range(len(ranked))]
    ax.plot(share_of_customers, pareto, color=ACCENT, linewidth=2)
    ax.axvline(20, linestyle="--", color="grey", linewidth=1)
    ax.set_title("Revenue concentration: cumulative share of revenue by customers")
    ax.set_xlabel("Share of customers, ranked by spend (%)")
    ax.set_ylabel("Cumulative revenue (%)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES / "revenue_concentration.png", dpi=150)
    plt.close(fig)

    lines = [
        "# Findings",
        "",
        "Generated by `src/analysis.py` from the marts in `data/marts/`.",
        "Revenue is in GBP because the source retailer is UK-based.",
        "",
        "## Headline numbers",
        "",
        f"- Period covered: {orders['order_date'].min()} to {orders['order_date'].max()}",
        f"- Revenue: GBP {total_revenue:,.0f}",
        f"- Orders (invoices): {total_orders:,}",
        f"- Customers with at least one identified order: {total_customers:,}",
        f"- Average order value: GBP {aov:,.2f}",
        f"- Customers who ordered more than once: {repeat_customers:,} ({repeat_rate:.1f}% of customers)",
        f"- Share of revenue from repeat customers: {repeat_revenue_share:.1f}%",
        f"- Top 20% of customers by spend: {top20_share:.1f}% of revenue",
        "",
        "## Seasonality",
        "",
        f"- Strongest month: {best_month['year_month']} with GBP {best_month['revenue']:,.0f} from {int(best_month['orders']):,} orders",
        f"- Weakest month: {worst_month['year_month']} with GBP {worst_month['revenue']:,.0f} from {int(worst_month['orders']):,} orders",
        "",
        "![Monthly revenue](figures/monthly_revenue.png)",
        "",
        "## Customer segments (RFM)",
        "",
        "| Segment | Customers | Revenue (GBP) | Avg revenue per customer | Avg orders | Avg days since last order |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in segments.itertuples():
        lines.append(
            f"| {row.segment} | {row.customers:,} | {row.revenue:,.0f} | {row.avg_revenue_per_customer:,.0f} "
            f"| {row.avg_orders:.1f} | {row.avg_recency_days:.0f} |"
        )

    lines += [
        "",
        "![Revenue by segment](figures/segment_revenue.png)",
        "",
        "## Retention",
        "",
        f"- Month 1 retention: {retention_at(1):.1f}% of a cohort orders again the month after their first order",
        f"- Retention stays in a {retention_band} band for months 1 to 12 rather than decaying to zero: "
        "customers who come back tend to keep coming back, which fits a mostly business customer base.",
        "- The bumps at month 3 and again at months 11-12 line up with the Christmas gift-buying season.",
        "",
        "![Cohort retention](figures/cohort_retention.png)",
        "",
        "## Concentration",
        "",
        f"- The top 20% of customers generate {top20_share:.1f}% of revenue",
        f"- The 20 best-selling products generate {top20_product_share:.1f}% of revenue",
        f"- United Kingdom share of revenue: {uk_share:.1f}%",
        "",
        "![Revenue concentration](figures/revenue_concentration.png)",
        "",
        "## Top 10 products by revenue",
        "",
        "| Stock code | Description | Revenue (GBP) |",
        "| --- | --- | --- |",
    ]
    for (code, description), revenue in top_products.items():
        lines.append(f"| {code} | {str(description)[:60]} | {revenue:,.0f} |")

    lines += [
        "",
        "## Largest non-UK markets",
        "",
        "| Country | Revenue (GBP) |",
        "| --- | --- |",
    ]
    for country, revenue in non_uk.head(8).items():
        lines.append(f"| {country} | {revenue:,.0f} |")

    (REPORTS_DIR / "findings.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:26]))
    print(f"\nWrote {REPORTS_DIR / 'findings.md'} and {len(list(FIGURES.glob('*.png')))} figures")


if __name__ == "__main__":
    main()
