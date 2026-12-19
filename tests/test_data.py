"""Test the notebook functions without downloading data or running the UI."""
import json
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture(scope="module")
def pipeline():
    notebook = json.loads(Path("data.ipynb").read_text(encoding="utf-8"))
    functions = {}
    for cell in notebook["cells"]:
        if "functions" in cell["metadata"].get("tags", []):
            exec("".join(cell["source"]), functions)
    return functions


@pytest.fixture
def rides():
    return pd.DataFrame({
        "ride_id": ["1", "2", "3"],
        "start_station_id": ["001", "001", "C"],
        "end_station_id": ["B", "B", "001"],
        "start_station_name": ["A", "A", "C"],
        "end_station_name": ["B", "B", "A"],
        "start_lat": [40, 42, 95], "start_lng": [-74, -74, -74],
        "end_lat": [41, 41, None], "end_lng": [-73, -73, -74],
        "started_at": ["2025-06-03 07:10", "2025-06-03 08:15", "2025-06-03 06:55"],
        "ended_at": ["2025-06-03 07:25", "2025-06-03 08:30", "2025-06-03 07:05"],
    })


@pytest.mark.parametrize("nested", [False, True])
def test_local_csv_and_cleaning(tmp_path, pipeline, rides, nested):
    path = tmp_path / "month.csv"
    if nested:
        (path / "__MACOSX").mkdir(parents=True)
        (path / "__MACOSX" / "._month.csv").write_text("ignore")
    csv = path / path.name if nested else path
    pd.concat([rides, rides.iloc[:1]]).to_csv(csv, index=False)
    cleaned, report = pipeline["clean_rides"](pipeline["read_rides"](path))
    assert report["duplicate ride ID"] == 1
    assert cleaned.start_station_id.tolist() == ["001", "001", "C"]


def test_missing_csv_reports_local_path(tmp_path, pipeline):
    with pytest.raises(FileNotFoundError, match="month.csv"):
        pipeline["read_rides"](tmp_path / "month.csv")


def test_missing_end_and_bad_times(pipeline, rides):
    rides.loc[0, "end_station_id"] = " "
    rides.loc[1, "ended_at"] = "bad"
    rides.loc[2, "ended_at"] = "2025-06-03 06:00"
    cleaned, report = pipeline["clean_rides"](rides)
    assert report["invalid times"] == 2
    events = pipeline["make_events"](cleaned)
    assert events.kind.tolist() == ["departure"]


def test_boundary(pipeline, rides):
    events = pipeline["make_events"](pipeline["clean_rides"](rides)[0])
    counts = pipeline["station_counts"](events, "2025-06-03 07:10", "2025-06-03 07:25")
    assert counts.net.to_dict() == {"001": -1}
    with pytest.raises(ValueError):
        pipeline["station_counts"](events, "2025-06-04", "2025-06-03")


def test_graph_inputs(pipeline, rides):
    events = pipeline["make_events"](pipeline["clean_rides"](rides)[0])
    counts = pipeline["station_counts"](events, "2025-06-03 07:00", "2025-06-03 10:00")
    assert counts.net.to_dict() == {"001": -1, "B": 2}
    locations = pipeline["station_locations"](events)
    assert locations.loc["001", "latitude"] == 41
    assert locations.loc["C", "valid_pairs"] == 0
    nodes, edges = pipeline["build_problem"](counts.join(locations))
    assert nodes.supply.sum() == 2 and nodes.demand.sum() == 1
    assert edges.columns.tolist() == ["origin", "destination", "distance_m"]
    assert edges[["origin", "destination"]].values.tolist() == [["B", "001"]]
    assert 83000 < edges.distance_m.iloc[0] < 85000
