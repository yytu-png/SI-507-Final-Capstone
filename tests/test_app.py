"""Check the three benchmark views and the live comparison."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_distance_limit_and_empty_plan():
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.radio[0].set_value("One scenario").run()
    assert not app.exception
    assert "42.560 bike-km (10.39%)" in app.info[0].value
    assert app.dataframe[0].value["Bikes delivered"].tolist() == [314, 314]

    app.checkbox[0].check().run()
    assert not app.exception
    assert "27 more bikes" in app.info[0].value
    assert app.dataframe[0].value["Bikes delivered"].tolist() == [165, 192]

    app.number_input[0].set_value(0).run()
    assert not app.exception
    assert app.dataframe[0].value["Bikes delivered"].sum() == 0


def test_benchmark_explores_three_factors():
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    assert app.dataframe[0].value["Stations"].tolist() == ["10", "20", "50", "All stations"]

    app.radio[0].set_value("Supply-demand balance").run()
    assert not app.exception
    summary = app.dataframe[0].value
    assert len(summary) == 6
    assert summary["Balance"].is_monotonic_increasing
    assert summary["Balance"].iloc[0] == 0.709

    app.radio[0].set_value("Transfer distance").run()
    app.selectbox[0].select("50").run()
    assert not app.exception
    summary = app.dataframe[0].value.set_index("Route limit")
    assert summary.loc["1 km", "Equal volume"] == 0
    assert summary.loc["Unrestricted", "Equal volume"] == 6


def test_network_size_controls_station_groups():
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert app.multiselect[0].label.startswith("Network size")
    app.multiselect[0].set_value(["10", "50"]).run()
    assert app.dataframe[0].value["Stations"].tolist() == ["10", "50"]
    app.selectbox[0].select("1 km").run()
    app.selectbox[1].select("Weekday Morning").run()
    assert not app.exception
    summary = app.dataframe[0].value.set_index("Stations")
    assert summary["Cases"].tolist() == [1, 1]
    assert summary.loc["10", "Saved (%)"] == 0
    assert summary.loc["50", "Extra bikes"] == 19
    assert summary["Saved (%)"].isna().tolist() == [False, True]
    app.multiselect[0].set_value([]).run()
    assert len(app.dataframe[0].value) == 4


def test_transfer_distance_controls_route_groups():
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.radio[0].set_value("Transfer distance").run()
    assert app.multiselect[0].label.startswith("Transfer distance")
    app.multiselect[0].set_value(["1 km", "Unrestricted"]).run()
    assert not app.exception
    summary = app.dataframe[0].value
    assert summary["Route limit"].tolist() == ["1 km", "Unrestricted"]
    assert summary["Flow delivered more"].tolist() == [16, 0]
    app.selectbox[0].select("50").run()
    app.multiselect[0].set_value(["1 km"]).run()
    assert not app.exception
    assert app.dataframe[0].value["Equal volume"].tolist() == [0]
    assert "No cases" in app.info[0].value
    app.multiselect[0].set_value([]).run()
    assert len(app.dataframe[0].value) == 4
