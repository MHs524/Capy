import pytest

from mhs.data.capture import REQUIRED_COLUMNS, check_rows


def good_row(**overrides):
    row = {
        "capture_id": "ST-A-V1-001",
        "structure_id": "A",
        "visit": "1",
        "sensor_id": "sonar-01",
        "modality": "sonar",
        "range_m": "2.5",
        "turbidity_proxy": "0.4",
        "ambient_light": "day",
        "chart_in_frame": "yes",
        "scale_bar_in_frame": "yes",
        "gain_db": "12",
    }
    row.update(overrides)
    return row


def test_valid_sheet_passes():
    report = check_rows([good_row(), good_row(capture_id="ST-A-V1-002")])
    assert report.ok, report.summary()


def test_missing_column_is_an_error():
    row = good_row()
    del row["turbidity_proxy"]
    report = check_rows([row])
    assert not report.ok
    assert "missing columns" in report.summary()


def test_duplicate_capture_id_is_an_error():
    report = check_rows([good_row(), good_row()])
    assert not report.ok
    assert "duplicate capture_id" in report.summary()


def test_range_outside_envelope_is_an_error():
    report = check_rows([good_row(range_m="25")])
    assert not report.ok
    assert "outside" in report.summary()


def test_turbidity_proxy_must_be_a_fraction():
    report = check_rows([good_row(turbidity_proxy="4")])
    assert not report.ok


def test_sonar_capture_needs_gain():
    report = check_rows([good_row(gain_db="")])
    assert not report.ok
    assert "gain_db" in report.summary()


def test_structure_without_chart_is_an_error():
    rows = [
        good_row(capture_id="ST-A-V1-001", chart_in_frame="no"),
        good_row(capture_id="ST-A-V1-002", chart_in_frame="no"),
    ]
    report = check_rows(rows)
    assert not report.ok
    assert "colour chart" in report.summary()


def test_empty_sheet_is_an_error():
    assert not check_rows([]).ok
