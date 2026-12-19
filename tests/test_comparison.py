"""Verify the transportation, timing and network measurements."""

import csv
from itertools import product

import pytest

import comparison
from benchmark import DISTANCE_LIMITS, RESULTS, STATION_LIMITS, benchmark
from comparison import compare
from graph import TransferGraph, load_scenarios


def test_cost_and_time_differences():
    graph = TransferGraph(
        ("A", "B", "X", "Y"), {"A": 1, "B": 1}, {"X": 1, "Y": 1},
        {("A", "X"): 1, ("A", "Y"): 2, ("B", "X"): 2, ("B", "Y"): 9},
    )
    plans = comparison.run_algorithms(graph)
    # Fix the times to verify the rate independently of test machine speed.
    plans["Greedy"]["runtime_ms"] = 1
    plans["Min-cost flow"]["runtime_ms"] = 11
    change = compare(plans)
    assert change["extra_bikes"] == 0
    assert change["saved_bike_km"] == 0.006
    assert change["bike_km_per_extra_ms"] == pytest.approx(0.0006)
    pct, ms = change["savings_pct"], change["extra_ms"]
    assert (pct, ms) == (60, 10)


def test_distance_limit_changes_delivery_volume():
    scenario = load_scenarios()["weekday_morning"]
    full = scenario.build_graph()
    local = scenario.build_graph(max_distance_m=1000)
    assert full.station_ids == local.station_ids
    assert full.balance_ratio == local.balance_ratio == 314 / 315
    assert (len(full.distance_m), len(local.distance_m)) == (1456, 171)
    unrestricted = compare(comparison.run_algorithms(full))
    assert unrestricted["extra_bikes"] == 0
    assert unrestricted["saved_bike_km"] == 42.560
    plans = comparison.run_algorithms(local)
    assert plans["Greedy"]["bikes_moved"] == 165
    assert plans["Min-cost flow"]["bikes_moved"] == 192
    restricted = compare(plans)
    assert restricted["extra_bikes"] == 27
    assert restricted["savings_pct"] is None


@pytest.mark.parametrize("bikes, cost, flow_bikes, flow_cost", [
    (1, 10, 2, 8),  # An apparent saving with different service levels.
    (0, 0, 0, 0),
    (2, 0, 2, 0),
])
def test_skip_noncomparable_plans(bikes, cost, flow_bikes, flow_cost):
    change = compare({
        "Greedy": {"bikes_moved": bikes, "bike_km": cost, "runtime_ms": 0.2},
        "Min-cost flow": {"bikes_moved": flow_bikes, "bike_km": flow_cost, "runtime_ms": 1},
    })
    assert change["extra_bikes"] == flow_bikes - bikes
    assert change["saved_bike_km"] is change["savings_pct"] is change["bike_km_per_extra_ms"] is None


def test_equal_times_and_equal_costs():
    plans = {
        "Greedy": {"bikes_moved": 1, "bike_km": 1, "runtime_ms": 1},
        "Min-cost flow": {"bikes_moved": 1, "bike_km": 1, "runtime_ms": 1},
    }
    tied = compare(plans)
    assert tied["savings_pct"] == tied["extra_ms"] == 0
    plans["Min-cost flow"]["bike_km"] = 0.95
    change = compare(plans)
    assert change["bike_km_per_extra_ms"] is None
    assert change["savings_pct"] == 5


@pytest.mark.parametrize("supply, demand, ratio", [
    (3, 4, 0.75), (4, 3, 0.75), (3, 3, 1), (0, 3, 0), (0, 0, None),
])
def test_balance_ratio(supply, demand, ratio):
    graph = TransferGraph(("A", "B"), {"A": supply} if supply else {},
                          {"B": demand} if demand else {}, {})
    assert graph.balance_ratio == ratio


def test_medians_exclude_warmup_and_alternate_order(monkeypatch):
    calls = []

    def record(name):
        def solver(graph):
            calls.append(name)
            return []
        return solver

    monkeypatch.setattr(comparison, "SOLVERS", {"G": record("G"), "F": record("F")})
    # Trial one takes 1 and 6 ms. Trial two takes 4 and 3 ms in reverse order.
    clock = iter([0, 1, 1, 7, 7, 11, 11, 14])
    monkeypatch.setattr(comparison, "perf_counter_ns", lambda: next(clock) * 1_000_000)
    plans = comparison.run_algorithms(TransferGraph((), {}, {}, {}), repeats=2)
    assert calls == ["G", "F", "G", "F", "F", "G"]
    assert plans["G"]["runtime_ms"] == 2
    assert plans["F"]["runtime_ms"] == 5


def test_benchmark_covers_every_graph_and_matches_saved_costs():
    with RESULTS.open(encoding="utf-8", newline="") as source:
        saved = list(csv.DictReader(source))
    expected = list(product(load_scenarios(), STATION_LIMITS, DISTANCE_LIMITS))
    assert len(saved) == len(expected)
    for key, row, stored in zip(expected, benchmark(repeats=1), saved, strict=True):
        scenario, limit, cutoff = key
        assert (row["scenario"], row["station_limit"], row["max_distance_m"]) == (
            scenario, limit or "all", cutoff or "all")
        for field in ("scenario", "station_limit", "max_distance_m", "greedy_bikes",
                      "flow_bikes", "greedy_bike_km", "flow_bike_km", "extra_bikes",
                      "balance_ratio", "stations", "routes", "supply", "demand"):
            assert str(row[field]) == stored[field]
        assert (row["savings_pct"] is None) == (row["extra_bikes"] != 0)
        if row["extra_bikes"]:
            assert stored["savings_pct"] == stored["saved_bike_km"] == ""
        else:
            assert float(stored["savings_pct"]) == pytest.approx(row["savings_pct"])
        assert float(stored["extra_ms"]) == pytest.approx(
            float(stored["flow_ms"]) - float(stored["greedy_ms"]), abs=1e-6)
