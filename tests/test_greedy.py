"""Check greedy route selection, balances and shared reporting."""

from collections import Counter
from copy import deepcopy

from graph import TransferGraph, load_scenarios
from greedy import greedy
from comparison import run_algorithms, summarize


def test_shortest_first_can_force_an_expensive_last_transfer():
    graph = TransferGraph(
        ("A", "B", "X", "Y"), {"A": 1, "B": 1}, {"X": 1, "Y": 1},
        {("B", "Y"): 5000, ("A", "Y"): 2000, ("B", "X"): 2000, ("A", "X"): 1000},
    )
    original = deepcopy(graph)
    transfers = greedy(graph)
    assert transfers == [("A", "X", 1, 1000), ("B", "Y", 1, 5000)]
    assert summarize(graph, transfers)["bike_km"] == 6
    assert run_algorithms(graph)["Min-cost flow"]["bike_km"] == 4
    assert graph == original


def test_equal_distances_use_station_ids_and_split_supply():
    graph = TransferGraph(
        ("A", "B", "X", "Y"), {"A": 4, "B": 2}, {"X": 3, "Y": 5},
        {("B", "Y"): 500, ("A", "Y"): 500, ("A", "X"): 500},
    )
    result = run_algorithms(graph)["Greedy"]
    assert result["transfers"] == [
        ("A", "X", 3, 500), ("A", "Y", 1, 500), ("B", "Y", 2, 500),
    ]
    assert result["bikes_moved"] == 6
    assert result["bike_km"] == 3
    assert result["remaining_supply"] == 0
    assert result["unmet_demand"] == 2


def test_no_allowed_transfers():
    graph = TransferGraph(("A", "X"), {"A": 3}, {"X": 2}, {})
    assert greedy(graph) == []
    assert summarize(graph, []) == {
        "bikes_moved": 0, "remaining_supply": 3, "unmet_demand": 2, "bike_km": 0,
    }


def test_greedy_respects_each_scenario_and_cutoff():
    for scenario in load_scenarios().values():
        for limit in (20, 50, None):
            for cutoff in (1000, 2000, 3000, None):
                graph = scenario.build_graph(station_limit=limit, max_distance_m=cutoff)
                sent, received = Counter(), Counter()
                for origin, destination, bikes, meters in greedy(graph):
                    assert meters == graph.distance_m[origin, destination]
                    assert isinstance(bikes, int) and bikes > 0
                    sent[origin] += bikes
                    received[destination] += bikes
                    assert sent[origin] <= graph.supply[origin]
                    assert received[destination] <= graph.demand[destination]
                if cutoff is None:
                    assert sum(sent.values()) == graph.upper_bound
