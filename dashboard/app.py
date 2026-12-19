"""Streamlit dashboard for the Online Retail II customer analytics project.

Run locally with:  streamlit run dashboard/app.py
The app reads the committed marts in data/marts/, so it starts in a second and
does not need the 45 MB source workbook.
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

MARTS = Path(__file__).resolve().parents[1] / "data" / "marts"
ACCENT = "#d98c3f"
MAIN = "#1f4e5f"

st.set_page_config(page_title="Retail customer analytics", page_icon="📊", layout="wide")



@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(MARTS / f"{name}.parquet")


orders = load("fact_orders")
customers = load("dim_customer")
cohorts = load("agg_cohort_retention")
products = load("agg_product_monthly")

orders["order_date"] = pd.to_datetime(orders["order_date"])

# ------------------------------------------------------------------ sidebar
st.sidebar.header("Filters")
min_date, max_date = orders["order_date"].min().date(), orders["order_date"].max().date()
date_range = st.sidebar.date_input(
    "Order date",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:  # a single date picked
    start = end = date_range[0]

segment_choice = st.sidebar.selectbox(
    "Customer segment",
    ["All segments"] + sorted(customers["segment"].unique()),
    help="RFM segment, scored over the full two-year period.",
)

# ------------------------------------------------------------------ filters
if segment_choice == "All segments":
    filtered_customers = customers
else:
    filtered_customers = customers[customers["segment"] == segment_choice]
filtered_orders = orders[
    (orders["order_date"].dt.date >= start)
    & (orders["order_date"].dt.date <= end)
    & (orders["customer_id"].isin(filtered_customers["customer_id"]))
]

revenue = filtered_orders["revenue"].sum()
n_orders = filtered_orders["invoice_no"].nunique()
n_customers = filtered_orders["customer_id"].nunique()
aov = revenue / n_orders if n_orders else 0
segment_revenue_total = filtered_customers["monetary"].sum()
repeat_share = (
    100 * filtered_customers.loc[filtered_customers["orders"] >= 2, "monetary"].sum() / segment_revenue_total
    if segment_revenue_total
    else 0
)

st.title("Online retail: customer and revenue analytics")
st.caption(
    "Source: UCI Machine Learning Repository, Online Retail II "
    "(UK online giftware retailer, Dec 2009 - Dec 2011). Revenue in GBP."
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Revenue", f"£{revenue:,.0f}")
k2.metric("Orders", f"{n_orders:,}")
k3.metric("Customers", f"{n_customers:,}")
k4.metric("Avg order value", f"£{aov:,.0f}")
k5.metric("Revenue from repeat customers", f"{repeat_share:.0f}%")

tab_overview, tab_customers, tab_retention, tab_products = st.tabs(
    ["Overview", "Customer segments", "Retention", "Products"]
)

# ----------------------------------------------------------------- overview
with tab_overview:
    monthly_filtered = (
        filtered_orders.groupby("year_month")
        .agg(revenue=("revenue", "sum"), orders=("invoice_no", "nunique"))
        .reset_index()
        .sort_values("year_month")
    )
    fig = go.Figure()
    fig.add_bar(
        x=monthly_filtered["year_month"],
        y=monthly_filtered["revenue"],
        name="Revenue",
        marker_color=MAIN,
    )
    fig.add_scatter(
        x=monthly_filtered["year_month"],
        y=monthly_filtered["orders"],
        name="Orders",
        yaxis="y2",
        mode="lines+markers",
        line=dict(color=ACCENT, width=2),
    )
    fig.update_layout(
        title="Monthly revenue and orders",
        yaxis=dict(title="Revenue (GBP)"),
        yaxis2=dict(title="Orders", overlaying="y", side="right", showgrid=False),
        legend=dict(orientation="h", y=1.12),
        margin=dict(t=70, b=10),
    )
    st.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)
    with left:
        country_rev = (
            filtered_orders.groupby("country")["revenue"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )
        fig_country = px.bar(
            country_rev.iloc[::-1],
            x="revenue",
            y="country",
            orientation="h",
            title="Revenue by country (top 10)",
            color_discrete_sequence=[MAIN],
        )
        fig_country.update_layout(xaxis_title="Revenue (GBP)", yaxis_title="")
        st.plotly_chart(fig_country, width="stretch")
    with right:
        st.info(
            "**How to read this dashboard.** Every number is recomputed from the "
            "filtered order table, so the sidebar filters flow through all four tabs. "
            "RFM segments are scored 1-5 on recency, frequency and monetary value "
            "using quintiles over the full period."
        )
        st.markdown(
            f"""
**Data window:** {start} to {end}

**Orders in view:** {n_orders:,}

**Customers in view:** {n_customers:,}

**Average order value:** £{aov:,.0f}

Orders are invoices. A customer is a row with a Customer ID; guest orders without
an ID are excluded upstream because they cannot be attributed.
"""
        )

# --------------------------------------------------------- customer segments
with tab_customers:
    seg = (
        filtered_customers.groupby("segment")
        .agg(customers=("customer_id", "count"), revenue=("monetary", "sum"), avg_orders=("orders", "mean"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    c1, c2 = st.columns(2)
    with c1:
        fig_seg = px.bar(
            seg.sort_values("revenue"),
            x="revenue",
            y="segment",
            orientation="h",
            title="Revenue by segment",
            color_discrete_sequence=[MAIN],
        )
        fig_seg.update_layout(xaxis_title="Revenue (GBP)", yaxis_title="")
        st.plotly_chart(fig_seg, width="stretch")
    with c2:
        fig_tree = px.treemap(
            seg,
            path=["segment"],
            values="customers",
            title="Customers by segment",
            color="revenue",
            color_continuous_scale="Blues",
        )
        st.plotly_chart(fig_tree, width="stretch")

    fig_scatter = px.scatter(
        filtered_customers,
        x="recency_days",
        y="monetary",
        color="segment",
        size="orders",
        hover_data=["customer_id", "orders", "country"],
        title="Customers: recency vs total spend (bubble size = orders)",
        log_y=True,
    )
    fig_scatter.update_layout(xaxis_title="Days since last order", yaxis_title="Total spend (GBP, log scale)")
    st.plotly_chart(fig_scatter, width="stretch")

    st.dataframe(
        seg.rename(
            columns={
                "segment": "Segment",
                "customers": "Customers",
                "revenue": "Revenue (GBP)",
                "avg_orders": "Avg orders",
            }
        ),
        width="stretch",
        hide_index=True,
    )

# ---------------------------------------------------------------- retention
with tab_retention:
    pivot = cohorts[cohorts["month_index"] <= 12].pivot(
        index="cohort_month", columns="month_index", values="retention_pct"
    )
    fig_cohort = px.imshow(
        pivot,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale="Blues",
        labels=dict(x="Months since first order", y="Cohort (first order month)", color="Retained %"),
        title="Cohort retention: share of each signup cohort that ordered again",
    )
    st.plotly_chart(fig_cohort, width="stretch")

    curve = cohorts.groupby("month_index").agg(
        customers=("customers", "sum"), cohort_size=("cohort_size", "sum")
    ).reset_index()
    curve["retention_pct"] = 100 * curve["customers"] / curve["cohort_size"]
    fig_curve = px.line(
        curve[curve["month_index"] <= 12],
        x="month_index",
        y="retention_pct",
        markers=True,
        title="Average retention curve (weighted by cohort size)",
    )
    fig_curve.update_layout(xaxis_title="Months since first order", yaxis_title="Retained (%)")
    st.plotly_chart(fig_curve, width="stretch")

# ----------------------------------------------------------------- products
with tab_products:
    product_rev = (
        products.groupby(["stock_code", "description"])["revenue"]
        .sum()
        .sort_values(ascending=False)
        .head(15)
        .reset_index()
    )
    fig_prod = px.bar(
        product_rev.iloc[::-1],
        x="revenue",
        y="description",
        orientation="h",
        title="Top 15 products by revenue",
        color_discrete_sequence=[ACCENT],
    )
    fig_prod.update_layout(xaxis_title="Revenue (GBP)", yaxis_title="")
    st.plotly_chart(fig_prod, width="stretch")

    monthly_product = products[products["stock_code"].isin(product_rev["stock_code"].head(6))]
    fig_stack = px.area(
        monthly_product,
        x="year_month",
        y="revenue",
        color="description",
        title="Monthly revenue for the six best-selling products",
    )
    fig_stack.update_layout(xaxis_title="", yaxis_title="Revenue (GBP)")
    st.plotly_chart(fig_stack, width="stretch")

st.caption(
    "Built by Saad Shalabi. Data: UCI Online Retail II (CC BY 4.0). "
    "Cleaning rules and row counts: reports/data_quality.md. Numbers: reports/findings.md."
)
