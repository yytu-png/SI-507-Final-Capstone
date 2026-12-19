"""Explore Citi Bike redistribution by network size, balance or route length."""

import pandas as pd
import streamlit as st

from benchmark import RESULTS
from comparison import REPEATS, compare, describe, run_algorithms
from graph import load_scenarios


def median_chart(table, *, x, y, color, height):
    """Keep zero medians and unavailable savings distinct on the chart."""
    values = table[y]
    fmt = "{:.2f}%" if y == "Saved (%)" else "{:.3f}"
    # Only the label sits at the baseline when the median is undefined.
    plot = table.assign(
        label=values.map(lambda v: "N/A" if pd.isna(v) else fmt.format(v)),
        label_y=values.fillna(0),
    )
    scale = {"zero": True}
    if values.dropna().eq(0).all():
        scale["domain"] = [0, 1]
    st.vega_lite_chart(plot, {
        "height": height,
        "encoding": {
            "x": {"field": x, "type": "ordinal", "sort": table[x].tolist(),
                  "axis": {"labelAngle": 0}},
            "tooltip": [{"field": x, "type": "ordinal"},
                        {"field": "label", "type": "nominal", "title": y},
                        {"field": "Equal volume", "type": "quantitative"},
                        {"field": "Cases", "type": "quantitative"}],
        },
        "layer": [
            {"mark": {"type": "bar", "color": color},
             "encoding": {"y": {"field": y, "type": "quantitative", "scale": scale}}},
            {"mark": {"type": "text", "dy": -10, "fontSize": 13, "color": color},
             "encoding": {"y": {"field": "label_y", "type": "quantitative", "title": y},
                          "text": {"field": "label", "type": "nominal"}}},
        ],
    }, use_container_width=True)


def show_benchmark(view):
    """Compare one factor at a time using the saved trials."""
    if not RESULTS.exists():
        st.info("Run `python benchmark.py` to create results.csv.")
        return

    data = pd.read_csv(RESULTS, dtype={"station_limit": str, "max_distance_m": str})
    data["Window"] = data.scenario.str.replace("_", " ").str.title()
    data["Stations"] = data.station_limit.replace("all", "All stations")
    data["Route limit"] = data.max_distance_m.map(
        {"1000": "1 km", "2000": "2 km", "3000": "3 km", "all": "Unrestricted"}
    )

    sizes = ["10", "20", "50", "All stations"]
    limits = ["1 km", "2 km", "3 km", "Unrestricted"]
    if view == "Supply-demand balance":
        cap = st.selectbox("Route limit", limits[::-1])
        size = st.selectbox("Busiest stations", ["Compare all sizes", *sizes], index=3)
        data = data[data["Route limit"] == cap]
        if size != "Compare all sizes":
            data = data[data.Stations == size]
    else:
        primary, secondary, period = st.columns([2, 1, 1])
        if view == "Network size":
            x = "Stations"
            selected = primary.multiselect("Network size (busiest stations)", sizes,
                                           placeholder="Compare all sizes")
            cap = secondary.selectbox("Route limit", limits[::-1])
            data = data[data["Route limit"] == cap]
        else:
            x = "Route limit"
            selected = primary.multiselect("Transfer distance (route limit)", limits,
                                           placeholder="Compare all route limits")
            size = secondary.selectbox("Busiest stations", ["Compare all sizes", *sizes])
            if size != "Compare all sizes":
                data = data[data.Stations == size]
        if selected:
            data = data[data[x].isin(selected)]
        window = period.selectbox("Time window", ["All windows", *data.Window.unique()])
        if window != "All windows":
            data = data[data.Window == window]

    if view == "Supply-demand balance":
        st.caption("Balance is the smaller of supply and demand divided by the larger. "
                   "A value of 1 means they are equal. Each point represents one graph.")
        table = data.sort_values("balance_ratio")[[
            "Window", "stations", "supply", "demand", "balance_ratio",
            "savings_pct", "extra_ms", "extra_bikes"]].copy()
        table.columns = ["Window", "Stations", "Supply", "Demand", "Balance",
                         "Saved (%)", "Extra ms", "Extra bikes"]
        x = "Balance"
        chart = st.scatter_chart
    else:
        groups = data.groupby(x, sort=False)
        table = groups[["savings_pct", "extra_ms", "extra_bikes"]].median()
        table.columns = ["Saved (%)", "Extra ms", "Extra bikes"]
        table["Equal volume"] = groups.extra_bikes.agg(lambda bikes: bikes.eq(0).sum())
        table["Flow delivered more"] = groups.extra_bikes.agg(lambda bikes: bikes.gt(0).sum())
        table["Cases"] = groups.size()
        table = table.reset_index()
        chart = median_chart
        st.caption("Bars show medians. Savings use only equal positive deliveries with positive "
                   "greedy cost. 0% means no median savings. N/A means no comparable cases.")

    left, right = st.columns(2)
    with left:
        if table["Saved (%)"].isna().all():
            st.info("No cases have equal positive deliveries and a positive greedy cost.")
        else:
            chart(table, x=x, y="Saved (%)", color="#008774", height=240)
    with right:
        chart(table, x=x, y="Extra ms", color="#4166AC", height=240)
    st.dataframe(table.round(3), hide_index=True, use_container_width=True)
    if view == "Supply-demand balance":
        st.caption("Extra bikes shows how many more bikes flow delivered than greedy.")
    else:
        st.caption("Extra ms and Extra bikes are medians across all cases. "
                   "Equal volume and Flow delivered more count cases.")
    st.download_button("Download selected results", data.to_csv(index=False), "comparisons.csv")


@st.cache_data(show_spinner=False)
def measure(graph):
    """Keep timings stable while inspecting the same plan."""
    return run_algorithms(graph, repeats=REPEATS)


def show_scenario():
    """Run both solvers on a custom graph and inspect the resulting plans."""
    scenarios = load_scenarios()
    period = st.selectbox("Time window", list(scenarios),
                          format_func=lambda s: s.replace("_", " ").title())
    scenario = scenarios[period]
    count = len(scenario.stations)
    limit = st.slider("Busiest stations", 1, count, count)
    cutoff = None
    if st.checkbox("Limit transfer distance"):
        cutoff = st.number_input("Maximum meters per route", min_value=0, value=1000, step=100)

    graph = scenario.build_graph(station_limit=limit, max_distance_m=cutoff)
    results = measure(graph)
    change = compare(results)
    balance = graph.balance_ratio
    ratio = f"{balance:.3f}" if balance is not None else "undefined"
    st.caption(f"Supply {sum(graph.supply.values())} · Demand {sum(graph.demand.values())} · "
               f"Balance {ratio} · {len(graph.distance_m)} routes")
    table = pd.DataFrame.from_dict(results, orient="index")[["bikes_moved", "bike_km", "runtime_ms"]]
    table.columns = ["Bikes delivered", "Bike-km", "Median ms"]
    st.dataframe(table.round(4), use_container_width=True)
    st.info(f"{describe(change)} Extra time for flow: {change['extra_ms']:+.3f} ms")

    stations = scenario.stations.set_index("station_id").loc[list(graph.station_ids)]
    with st.expander("Station balances"):
        st.caption("Net is arrivals minus departures. Negative values indicate shortages.")
        st.dataframe(stations[["name", "arrivals", "departures", "net"]].sort_values("net"),
                     use_container_width=True)
    with st.expander("Transfer routes"):
        method = st.selectbox("Plan", list(results))
        plan = pd.DataFrame(results[method]["transfers"],
                            columns=["Origin", "Destination", "Bikes", "Meters"])
        if plan.empty:
            st.write("No transfers in this plan.")
            return
        for side in ["Origin", "Destination"]:
            plan[side] = plan[side] + " · " + plan[side].map(stations.name).fillna("")
        origin = st.selectbox("From", ["All stations", *sorted(plan.Origin.unique())])
        if origin != "All stations":
            plan = plan[plan.Origin == origin]
        st.dataframe(plan, hide_index=True, use_container_width=True)
        st.download_button("Download routes", plan.to_csv(index=False), f"{period}-{method}.csv")


st.set_page_config(page_title="Citi Bike redistribution", layout="wide")
st.title("Citi Bike redistribution")
st.write("How much distance does minimum-cost flow save over greedy, and how much longer does it take?")
st.caption("Jersey City · June 2025 · One bike moved one kilometer costs one bike-km.")
view = st.radio("Explore", ["Network size", "Supply-demand balance", "Transfer distance", "One scenario"],
                horizontal=True)
if view == "One scenario":
    show_scenario()
else:
    show_benchmark(view)
