"""Check the exact objective independently of path selection and tie breaking."""

from collections import Counter
from copy import deepcopy
from itertools import product

from graph import TransferGraph, load_scenarios
from comparison import run_algorithms
from min_cost_flow import min_cost_flow


def test_reroute_for_minimum_cost():
    graph = TransferGraph(
        ("A", "B", "X", "Y"), {"A": 1, "B": 1}, {"X": 1, "Y": 1},
        {("A", "X"): 1, ("A", "Y"): 2, ("B", "X"): 2, ("B", "Y"): 9},
    )
    results = run_algorithms(graph)
    assert results["Greedy"]["bike_km"] == 0.010
    assert results["Min-cost flow"]["bikes_moved"] == 2
    assert results["Min-cost flow"]["bike_km"] == 0.004


def test_small_networks_against_exhaustive_allocations():
    # Each of four routes can be missing, free, cheap or expensive.
    pairs = list(product("AB", "XY"))
    for costs in product([None, 0, 1, 5], repeat=4):
        edges = {p: c for p, c in zip(pairs, costs) if c is not None}
        graph = TransferGraph(tuple("ABXY"), {"A": 2, "B": 1}, {"X": 1, "Y": 2}, edges)
        best = (0, 0)
        for ax, ay, bx, by in product(range(2), range(3), range(2), range(2)):
            if ax + ay > 2 or bx + by > 1 or ax + bx > 1 or ay + by > 2:
                continue
            counts = (ax, ay, bx, by)
            if any(n and c is None for n, c in zip(counts, costs)):
                continue
            cost = sum(n * c for n, c in zip(counts, costs) if n)
            best = min(best, (-sum(counts), cost))
        plan = min_cost_flow(graph)
        assert (-sum(n for _, _, n, _ in plan), sum(n*c for _, _, n, c in plan)) == best


def test_flow_feasibility_and_dominance():
    for scenario in load_scenarios().values():
        for cutoff in (0, 1000, None):
            graph = scenario.build_graph(max_distance_m=cutoff)
            original = deepcopy(graph)
            results = run_algorithms(graph)
            assert graph == original
            exact = results["Min-cost flow"]
            sent, received = Counter(), Counter()
            for a, b, n, meters in exact["transfers"]:
                assert graph.distance_m[a, b] == meters
                assert isinstance(n, int) and n > 0
                sent[a] += n
                received[b] += n
            assert sent <= Counter(graph.supply)
            assert received <= Counter(graph.demand)
            if cutoff is None:
                assert exact["bikes_moved"] == graph.upper_bound
            for other in results.values():
                assert (-exact["bikes_moved"], exact["bike_km"]) <= (
                    -other["bikes_moved"], other["bike_km"])
