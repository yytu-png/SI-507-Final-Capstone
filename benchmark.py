"""Compare networks of different sizes and supply-demand balances under four route limits."""

import csv
from pathlib import Path

from comparison import REPEATS, compare, run_algorithms
from graph import load_scenarios

RESULTS = Path(__file__).with_name("results.csv")
STATION_LIMITS = (10, 20, 50, None)
DISTANCE_LIMITS = (1000, 2000, 3000, None)


def benchmark(repeats=REPEATS):
    """Yield one paired observation per graph, recording balance before route filtering."""
    for scenario, data in load_scenarios().items():
        for limit in STATION_LIMITS:
            for cutoff in DISTANCE_LIMITS:
                graph = data.build_graph(station_limit=limit, max_distance_m=cutoff)
                results = run_algorithms(graph, repeats=repeats)
                greedy, flow = results["Greedy"], results["Min-cost flow"]
                yield {
                    "scenario": scenario,
                    "station_limit": limit if limit is not None else "all",
                    "max_distance_m": cutoff if cutoff is not None else "all",
                    "stations": len(graph.station_ids),
                    "routes": len(graph.distance_m),
                    "supply": sum(graph.supply.values()),
                    "demand": sum(graph.demand.values()),
                    "balance_ratio": graph.balance_ratio,
                    "greedy_bikes": greedy["bikes_moved"],
                    "flow_bikes": flow["bikes_moved"],
                    "greedy_bike_km": greedy["bike_km"],
                    "flow_bike_km": flow["bike_km"],
                    "repeats": repeats,
                    "greedy_ms": greedy["runtime_ms"],
                    "flow_ms": flow["runtime_ms"],
                    **compare(results),
                }


if __name__ == "__main__":
    rows = list(benchmark())
    with RESULTS.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} paired comparisons to {RESULTS.name}.")
