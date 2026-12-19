"""Run both solvers on one graph and compare their cost, time and deliveries."""

from statistics import median
from time import perf_counter_ns

from graph import TransferGraph
from greedy import greedy
from min_cost_flow import min_cost_flow

REPEATS = 10
SOLVERS = {"Greedy": greedy, "Min-cost flow": min_cost_flow}


def summarize(graph: TransferGraph, transfers):
    """Calculate the same volume and distance metrics for every solver."""
    moved = sum(bikes for _, _, bikes, _ in transfers)
    bike_meters = sum(bikes * meters for _, _, bikes, meters in transfers)
    return {
        "bikes_moved": moved,
        "remaining_supply": sum(graph.supply.values()) - moved,
        "unmet_demand": sum(graph.demand.values()) - moved,
        "bike_km": bike_meters / 1000,
    }


def run_algorithms(graph: TransferGraph, repeats=1):
    """Measure solver calls only. Warm up repeated trials and alternate who runs first."""
    if repeats < 1:
        raise ValueError("repeats must be positive")
    if repeats > 1:
        for solver in SOLVERS.values():
            solver(graph)
    times = {name: [] for name in SOLVERS}
    plans = {}
    for trial in range(repeats):
        order = SOLVERS if trial % 2 == 0 else reversed(SOLVERS)
        for name in order:
            solver = SOLVERS[name]
            start = perf_counter_ns()
            transfers = solver(graph)
            elapsed = perf_counter_ns() - start
            times[name].append(elapsed)
            plans[name] = transfers
    return {
        name: {
            "transfers": plans[name],
            "runtime_ms": median(times[name]) / 1_000_000,
            **summarize(graph, plans[name]),
        }
        for name in SOLVERS
    }


def compare(results):
    """Compare equal volumes only. Report differences in service separately."""
    greedy, flow = results["Greedy"], results["Min-cost flow"]
    extra_bikes = flow["bikes_moved"] - greedy["bikes_moved"]
    extra_ms = round(flow["runtime_ms"] - greedy["runtime_ms"], 6)
    saved_km = savings_pct = rate = None
    if extra_bikes == 0 and greedy["bikes_moved"] and greedy["bike_km"] > 0:
        # Subtract in integer bike-meters before converting to bike-km.
        baseline = round(greedy["bike_km"] * 1000)
        saved = baseline - round(flow["bike_km"] * 1000)
        saved_km = saved / 1000
        savings_pct = 100 * saved / baseline
        if extra_ms > 0:
            rate = saved_km / extra_ms
    return {
        "extra_bikes": extra_bikes,
        "saved_bike_km": saved_km,
        "savings_pct": savings_pct,
        "extra_ms": extra_ms,
        "bike_km_per_extra_ms": rate,
    }


def describe(change):
    """Summarize the difference in service or, for equal volumes, cost."""
    if change["extra_bikes"]:
        return f"Flow delivers {change['extra_bikes']} more bikes. Costs cover different volumes."
    if change["savings_pct"] is None:
        return "Greedy cost is zero, so percentage savings are undefined."
    return (f"Both plans deliver the same number of bikes. Flow saves "
            f"{change['saved_bike_km']:.3f} bike-km ({change['savings_pct']:.2f}%).")
