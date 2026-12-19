"""Compare greedy and minimum-cost flow for one Citi Bike time window."""

import argparse

from comparison import REPEATS, compare, describe, run_algorithms
from graph import load_scenarios


def main():
    """Select a scenario and print a summary, optionally including every transfer."""
    scenarios = load_scenarios()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario_id", nargs="?", default="weekday_morning",
                        choices=list(scenarios), help="Default: weekday_morning")
    parser.add_argument("--stations", type=int, help="Keep the N busiest stations")
    parser.add_argument("--max-distance-m", type=int, help="Maximum transfer distance in meters")
    parser.add_argument("--show-transfers", action="store_true", help="List individual transfers")
    args = parser.parse_args()

    scenario = scenarios[args.scenario_id]
    try:
        graph = scenario.build_graph(station_limit=args.stations,
                                     max_distance_m=args.max_distance_m)
    except ValueError as error:
        parser.error(str(error))

    ratio = graph.balance_ratio
    balance = f"{ratio:.3f}" if ratio is not None else "undefined"
    cutoff = "unrestricted" if args.max_distance_m is None else f"{args.max_distance_m} m"
    print(f"{args.scenario_id} | {len(graph.station_ids)} stations | "
          f"Balance {balance} | Route limit {cutoff}")
    print(f"Supply {sum(graph.supply.values())} | Demand {sum(graph.demand.values())} | "
          f"{len(graph.distance_m)} routes")

    results = run_algorithms(graph, repeats=REPEATS)
    print(f"\n{'Method':<16}{'Bikes':>8}{'Bike-km':>12}{'Median ms':>12}")
    for name, plan in results.items():
        print(f"{name:<16}{plan['bikes_moved']:>8}{plan['bike_km']:>12.3f}{plan['runtime_ms']:>12.4f}")

    change = compare(results)
    print(describe(change))
    print(f"Extra time for flow: {change['extra_ms']:+.4f} ms")

    if args.show_transfers:
        for name, plan in results.items():
            print(f"\n{name} transfers")
            for origin, destination, bikes, meters in plan["transfers"]:
                print(f"{origin} -> {destination}: {bikes} bikes, {meters} m")


if __name__ == "__main__":
    main()
