"""Partition the notebook exports by time window before building solver inputs."""

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data" / "processed"


@dataclass
class TransferGraph:
    """One time window with disjoint suppliers and receivers.

    Supply and demand are positive bike counts. Every edge runs from a
    supplier to a receiver and costs a nonnegative integer number of meters.
    Balanced and isolated stations remain in station_ids.
    """

    station_ids: tuple[str, ...]
    supply: dict[str, int]
    demand: dict[str, int]
    distance_m: dict[tuple[str, str], int]

    @property
    def upper_bound(self):
        """Distance limits may make this many transfers impossible."""
        return min(sum(self.supply.values()), sum(self.demand.values()))

    @property
    def balance_ratio(self):
        """Compare selected station totals before applying route constraints."""
        supply, demand = sum(self.supply.values()), sum(self.demand.values())
        larger = max(supply, demand)
        return min(supply, demand) / larger if larger else None


@dataclass
class Scenario:
    """Station balances and candidate transfers for a single time window."""

    stations: pd.DataFrame
    transfers: pd.DataFrame

    def build_graph(self, *, station_limit=None, max_distance_m=None):
        """Keep the busiest stations and edges within the inclusive distance limit."""
        if station_limit is not None and station_limit < 1:
            raise ValueError("station_limit must be positive")
        if max_distance_m is not None and max_distance_m < 0:
            raise ValueError("max_distance_m must be nonnegative")

        nodes = self.stations
        if station_limit is not None:
            nodes = nodes.sort_values(["activity", "station_id"], ascending=[False, True])
            nodes = nodes.head(station_limit)

        supply = {r.station_id: r.supply for r in nodes.itertuples() if r.supply > 0}
        demand = {r.station_id: r.demand for r in nodes.itertuples() if r.demand > 0}
        edges = self.transfers
        edges = edges[edges.origin.isin(supply) & edges.destination.isin(demand)]
        if max_distance_m is not None:
            edges = edges[edges.distance_m <= max_distance_m]
        distances = {(e.origin, e.destination): e.distance_m for e in edges.itertuples()}
        return TransferGraph(tuple(nodes.station_id), supply, demand, distances)


def load_scenarios(data_dir=DATA_DIR):
    """Read each CSV once and pair each station group with its own transfers."""
    data_dir = Path(data_dir)
    nodes = pd.read_csv(data_dir / "selected_stations.csv", dtype={"station_id": str})
    edges = pd.read_csv(data_dir / "transfers.csv", dtype={"origin": str, "destination": str})
    if nodes.scenario_id.isna().any() or edges.scenario_id.isna().any():
        raise ValueError("Every row must have a scenario_id")
    if not set(edges.scenario_id).issubset(nodes.scenario_id):
        raise ValueError("Transfers reference a scenario without station data")

    transfers = {key: group for key, group in edges.groupby("scenario_id")}
    scenarios = {}
    for key, stations in nodes.groupby("scenario_id", sort=False):
        # A window with only gains or only losses has no candidate transfers.
        routes = transfers.get(key, edges.iloc[:0])
        scenarios[key] = Scenario(stations.drop(columns="scenario_id"),
                                  routes.drop(columns="scenario_id"))
    return scenarios


def load_graph(scenario_id, *, station_limit=None, max_distance_m=None, data_dir=DATA_DIR):
    """Load a single graph. For repeated experiments, reuse load_scenarios()."""
    scenarios = load_scenarios(data_dir)
    if scenario_id not in scenarios:
        raise ValueError(f"Unknown scenario: {scenario_id}")
    return scenarios[scenario_id].build_graph(station_limit=station_limit,
                                              max_distance_m=max_distance_m)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario_id", help="Example: weekday_morning")
    parser.add_argument("--stations", type=int, help="Keep the N busiest stations")
    parser.add_argument("--max-distance-m", type=int, help="Maximum transfer distance in meters")
    args = parser.parse_args()
    graph = load_graph(args.scenario_id, station_limit=args.stations,
                       max_distance_m=args.max_distance_m)
    print(f"{args.scenario_id}: {len(graph.station_ids)} stations, {len(graph.distance_m)} edges")
    print(f"Supply {sum(graph.supply.values())}, demand {sum(graph.demand.values())}, "
          f"upper bound {graph.upper_bound} bikes")
