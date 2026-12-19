"""Verify scenario isolation and distance constraints on the notebook exports."""

import pandas as pd
import pytest

from graph import DATA_DIR, load_graph, load_scenarios


def test_partitions_keep_shared_station_ids_separate(tmp_path):
    (tmp_path / "selected_stations.csv").write_text(
        "scenario_id,station_id,supply,demand,activity\n"
        "am,A,3,0,3\nam,B,0,3,3\npm,A,0,5,5\npm,B,5,0,5\n"
        "quiet,A,0,0,2\n"
    )
    (tmp_path / "transfers.csv").write_text(
        "scenario_id,origin,destination,distance_m\n"
        "am,A,B,500\npm,B,A,500\n"
    )
    scenarios = load_scenarios(tmp_path)
    assert not scenarios["am"].build_graph(max_distance_m=499).distance_m
    assert scenarios["am"].build_graph().distance_m == {("A", "B"): 500}
    assert scenarios["pm"].build_graph().distance_m == {("B", "A"): 500}
    assert scenarios["quiet"].build_graph().distance_m == {}


def test_transfer_export_columns():
    header = pd.read_csv(DATA_DIR / "transfers.csv", nrows=0)
    assert header.columns.tolist() == ["scenario_id", "origin", "destination", "distance_m"]


@pytest.mark.parametrize("scenario", [
    "weekday_morning", "weekday_afternoon", "weekday_evening",
    "weekend_morning", "weekend_afternoon", "weekend_evening",
])
def test_full_graph_matches_one_scenario(scenario):
    nodes = pd.read_csv(DATA_DIR / "selected_stations.csv", dtype={"station_id": str})
    nodes = nodes[nodes.scenario_id == scenario].set_index("station_id")
    graph = load_graph(scenario)
    assert len(graph.station_ids) == len(nodes) == len(set(graph.station_ids))
    assert graph.supply == nodes.net[nodes.net > 0].to_dict()
    assert graph.demand == (-nodes.net[nodes.net < 0]).to_dict()
    assert set(graph.distance_m) == {(a, b) for a in graph.supply for b in graph.demand}
    assert all(d >= 0 for d in graph.distance_m.values())


def test_subsets_reproduce_original_morning():
    graph = load_graph("weekday_morning", station_limit=20)
    assert len(graph.station_ids) == 20
    assert len(graph.distance_m) == 90
    assert graph.upper_bound == 66
    assert graph.distance_m["JC115", "JC082"] == 250


def test_cutoff_is_inclusive_and_keeps_isolated_stations():
    graph = load_graph("weekday_morning")
    closest = min(graph.distance_m.values())
    limited = load_graph("weekday_morning", max_distance_m=closest)
    assert limited.station_ids == graph.station_ids
    assert limited.supply == graph.supply and limited.demand == graph.demand
    assert limited.distance_m == {k: d for k, d in graph.distance_m.items() if d == closest}
    assert not load_graph("weekday_morning", max_distance_m=closest - 1).distance_m


def test_invalid_options():
    with pytest.raises(ValueError, match="Unknown scenario"):
        load_graph("missing")
    with pytest.raises(ValueError, match="positive"):
        load_graph("weekday_morning", station_limit=0)
    with pytest.raises(ValueError, match="nonnegative"):
        load_graph("weekday_morning", max_distance_m=-1)
