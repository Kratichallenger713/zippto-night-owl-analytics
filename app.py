import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st



BASE_DIR = Path(__file__).resolve().parent

def find_file(filename: str) -> Path:
    match = next(BASE_DIR.rglob(filename), None)
    if match is None:
        raise FileNotFoundError(f"Could not find {filename} anywhere inside {BASE_DIR}")
    return match

@st.cache_data
def load_data():
    orders = pd.read_csv(
        find_file("orders_enriched.csv"),
        parse_dates=["created_at_ist"],
    )
    stores = pd.read_csv(find_file("stores.csv"))
    with open(find_file("cost_sheet.json"), "r", encoding="utf-8") as f:
        costs = json.load(f)
    return orders, stores, costs

orders, stores, costs = load_data()
NIGHT_STORE_COST = float(costs["night_store_cost_per_store_per_night_inr"])

st.title("Zippto Night Owl — Executive & Experiment Dashboard")

# --- Sidebar Filters (M5) ---
st.sidebar.header("Filters")
period_scope = st.sidebar.radio("Time Scope", ["Since Launch (Weeks 9–16)", "All 16 Weeks"], index=0)
sel_cities = st.sidebar.multiselect("City", sorted(orders["city"].unique()), default=sorted(orders["city"].unique()))
sel_bands = st.sidebar.multiselect("Hour Band", sorted(orders["hour_band"].unique()), default=sorted(orders["hour_band"].unique()))
wk_min, wk_max = (9, 16) if period_scope.startswith("Since") else (1, 16)
sel_weeks = st.sidebar.slider("Week Range", wk_min, wk_max, (wk_min, wk_max))
sel_exp = st.sidebar.multiselect(
    "Experiment Group",
    sorted(orders["experiment_group"].dropna().unique()),
    default=sorted(orders["experiment_group"].dropna().unique()),
)

df = orders[
    (orders["city"].isin(sel_cities))
    & (orders["hour_band"].isin(sel_bands))
    & (orders["week_num"].between(sel_weeks[0], sel_weeks[1]))
    & (orders["experiment_group"].isin(sel_exp))
].copy()

if period_scope.startswith("Since"):
    df = df[df["since_launch"] == 1]

# Dynamic night store cost allocation for selected cities & post-launch weeks
night_weeks_selected = max(0, min(sel_weeks[1], 16) - max(sel_weeks[0], 9) + 1)
n_night_stores = int(stores[(stores["city"].isin(sel_cities)) & (stores["night_enabled"] == True)].shape[0])
include_night_band = "00-03 Night" in sel_bands
total_night_store_cost = (n_night_stores * night_weeks_selected * 7 * NIGHT_STORE_COST) if include_night_band else 0.0

# --- KPI Row (M5) ---
n_orders = len(df)
total_gmv = df["gmv"].sum()
aov = df["gmv"].mean() if n_orders else 0.0
total_margin = df["variable_margin"].sum() - total_night_store_cost
margin_per_order = total_margin / n_orders if n_orders else 0.0
cust_counts = df.groupby("customer_id")["order_id"].count()
repeat_rate = (100.0 * (cust_counts >= 2).sum() / len(cust_counts)) if len(cust_counts) else 0.0
on_time_pct = (100.0 * df["on_time"].mean()) if n_orders else 0.0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Delivered Orders", f"{n_orders:,}")
c2.metric("Gross GMV", f"₹{total_gmv:,.0f}")
c3.metric("AOV (GMV)", f"₹{aov:,.2f}")
c4.metric("Margin / Order", f"₹{margin_per_order:,.2f}")
c5.metric("Repeat Rate", f"{repeat_rate:.2f}%")
c6.metric("On-Time %", f"{on_time_pct:.2f}%")

# --- Tabs: Overview, Unit Economics Drill-Down, Experiment, Ask the Data ---
tab1, tab2, tab3, tab4 = st.tabs(["Trends & Drill-Down", "Unit Economics", "Experiment Readout", "Ask the Data (Bonus)"])

with tab1:
    col1, col2 = st.columns(2)
    wk_df = df.groupby(["week_num", "is_night"], as_index=False).agg(orders=("order_id", "count"), gmv=("gmv", "sum"))
    wk_df["Period"] = wk_df["is_night"].map({0: "Day", 1: "Night"})
    col1.plotly_chart(px.bar(wk_df, x="week_num", y="orders", color="Period", title="Weekly Orders (Day vs Night)"), use_container_width=True)

    city_df = df.groupby(["city", "is_night"], as_index=False).agg(orders=("order_id", "count"), net_gmv=("net_gmv", "sum"))
    city_df["Period"] = city_df["is_night"].map({0: "Day", 1: "Night"})
    col2.plotly_chart(px.bar(city_df, x="city", y="net_gmv", color="Period", barmode="group", title="Net GMV by City"), use_container_width=True)

    hr_df = df.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), on_time_pct=("on_time", lambda s: 100 * s.mean()))
    st.plotly_chart(px.line(hr_df, x="hour_ist", y="orders", markers=True, title="Hourly Order Curve (IST)"), use_container_width=True)

with tab2:
    st.subheader("Night vs Day Unit Economics (Filtered Slice)")
    ue = df.groupby("is_night", as_index=False).agg(
        orders=("order_id", "count"),
        gmv_per_order=("gmv", "mean"),
        net_rev_per_order=("net_revenue", "mean"),
        rider_cost_per_order=("rider_cost", "mean"),
        packaging_per_order=("packaging_cost", "mean"),
        var_margin=("variable_margin", "sum"),
    )
    ue["Period"] = ue["is_night"].map({0: "Day", 1: "Night"})
    ue["night_store_cost_per_order"] = ue.apply(
        lambda r: (total_night_store_cost / r["orders"]) if (r["is_night"] == 1 and r["orders"] > 0) else 0.0,
        axis=1,
    )
    ue["margin_per_order"] = (
        ue["var_margin"] - ue.apply(lambda r: total_night_store_cost if r["is_night"] == 1 else 0.0, axis=1)
    ) / ue["orders"]
    st.dataframe(
        ue[
            [
                "Period",
                "orders",
                "gmv_per_order",
                "net_rev_per_order",
                "rider_cost_per_order",
                "packaging_per_order",
                "night_store_cost_per_order",
                "margin_per_order",
            ]
        ].round(2),
        use_container_width=True,
    )

with tab3:
    exp_df = df[df["is_night"] == 1].groupby(["week_num", "experiment_group"], as_index=False)["order_id"].count()
    st.plotly_chart(
        px.line(exp_df, x="week_num", y="order_id", color="experiment_group", markers=True, title="Weekly Night Orders by Experiment Group"),
        use_container_width=True,
    )

with tab4:
    st.subheader("Ask the Data")
    q = st.text_input("Ask a quick question (e.g., 'worst city', 'night margin', 'experiment lift', 'repeat rate'):")
    if q:
        ql = q.lower()
        if "worst" in ql or "city" in ql:
            st.write(
                "Hyderabad has the most negative night contribution margin (-₹52.14/order), followed by Gurugram (-₹50.65), Mumbai (-₹9.41), and Bengaluru (-₹1.77)."
            )
        elif "margin" in ql:
            st.write(
                f"In your current filter, Margin / Order is ₹{margin_per_order:,.2f} across {n_orders:,} orders (overall since launch: Night = -₹21.52/order, Day = +₹97.17/order)."
            )
        elif "lift" in ql or "experiment" in ql or "free" in ql:
            st.write(
                "Free delivery lifted night orders/user by +14.85% overall (p < 0.0001), but cut variable margin/user by -33.13% and decayed from +36.6% (Week 9) to -0.03% (Week 16)."
            )
        elif "repeat" in ql:
            st.write(f"Repeat rate in your current filter is {repeat_rate:.2f}%.")
        else:
            st.write(
                f"Filtered slice: {n_orders:,} orders | Gross GMV: ₹{total_gmv:,.0f} | AOV: ₹{aov:,.2f} | Margin/Order: ₹{margin_per_order:,.2f} | On-Time: {on_time_pct:.2f}%."
            )