"""Unit and API tests for the GTFS-lite ZIP feed importer."""

from __future__ import annotations

import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from transitlens.app import app
from transitlens.gtfs import (
    MAX_GTFS_UNCOMPRESSED_BYTES,
    MAX_GTFS_ZIP_BYTES,
    GtfsValidationError,
    parse_gtfs_lite_zip,
)
from transitlens.network import get_active_network, get_station_catalog, plan_trip, reset_active_network


def _build_gtfs_zip(files: dict[str, str], *, compress_type: int = zipfile.ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=compress_type) as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return buf.getvalue()


def _sample_gtfs_files() -> dict[str, str]:
    return {
        "feed/stops.txt": (
            "stop_id,stop_name,stop_lat,stop_lon,zone_id,wheelchair_boarding\n"
            "S1,Alpha Terminal,18.5200,73.8500,Core,1\n"
            "S2,Beta Junction,18.5300,73.8600,Core,1\n"
            "S3,Gamma Park,18.5450,73.8750,Outer,2\n"
        ),
        "feed/routes.txt": (
            "route_id,route_short_name,route_long_name,route_type,route_color\n"
            "R_METRO,M9,Express Metro,1,2563eb\n"
            "R_BUS,B9,Feeder Bus,3,#16a34a\n"
        ),
        "feed/trips.txt": (
            "trip_id,route_id\n"
            "T1,R_METRO\n"
            "T2,R_BUS\n"
        ),
        "feed/stop_times.txt": (
            "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
            "T1,23:55:00,23:56:00,S1,1\n"
            "T1,24:04:00,24:05:00,S2,2\n"
            "T2,09:00:00,09:00:00,S2,1\n"
            "T2,09:12:00,09:12:00,S3,2\n"
        ),
    }


def test_parse_gtfs_lite_zip_and_route_planning() -> None:
    payload = _build_gtfs_zip(_sample_gtfs_files())
    network, summary = parse_gtfs_lite_zip(payload, feed_name="pune_mini.zip", activate=False)

    assert summary.feed_name == "pune_mini.zip"
    assert summary.activated is False
    assert summary.station_count == 3
    assert summary.line_count == 2
    assert summary.edge_count == 2
    assert summary.skipped_rows == 0
    assert network.sample_data is False
    assert network.lines["R_METRO"].mode == "metro"
    assert network.lines["R_METRO"].color == "#2563eb"
    assert network.lines["R_BUS"].mode == "bus"
    assert network.stations["s3"].accessible is False
    assert 0 <= network.stations["s1"].x <= 820
    assert 0 <= network.stations["s1"].y <= 500

    # Post-midnight 23:56 -> 24:04 is 8 min; plus bus transfer wait (12//2 = 6 min) + 12 min bus = 26 min
    plan = plan_trip("Alpha Terminal", "Gamma Park", network=network)
    assert plan.origin.id == "s1"
    assert plan.destination.id == "s3"
    assert plan.transfers == 1
    assert plan.total_duration_min == 26
    assert plan.sample_data is False


def test_gtfs_one_way_service_reaches_terminal_but_has_no_return() -> None:
    client = TestClient(app)
    payload = _build_gtfs_zip(_sample_gtfs_files())
    response = client.post(
        "/api/v1/gtfs/import",
        files={"feed": ("one-way.zip", payload, "application/zip")},
        data={"activate": "true"},
    )
    assert response.status_code == 200
    edges = client.get("/api/v1/stations").json()["edges"]
    assert {(e["source"], e["target"]) for e in edges} == {("s1", "s2"), ("s2", "s3")}
    assert all(e["reverse_duration_min"] is None for e in edges)

    forward = client.post("/api/v1/plan", json={"origin": "s1", "destination": "s3"})
    assert forward.json()["path_station_ids"] == ["s1", "s2", "s3"]
    for language in ("en", "hi", "mr"):
        reverse = client.post(
            "/api/v1/plan", json={"origin": "s3", "destination": "s1", "language": language}
        )
        assert reverse.status_code == 404
        assert "Gamma Park" in reverse.json()["detail"]
        assert "Alpha Terminal" in reverse.json()["detail"]

    ask = client.post("/api/v1/ask", json={"query": "Gamma Park to Alpha Terminal"})
    assert ask.status_code == 200
    assert ask.json()["intent"] == "plan_trip"
    assert ask.json()["plan"] is None
    assert "No route from Gamma Park to Alpha Terminal" in ask.json()["explanation"]


def test_gtfs_keeps_fastest_observation_separately_in_each_direction() -> None:
    files = _sample_gtfs_files()
    files["feed/trips.txt"] += "RETURN,R_METRO\nSLOW,R_METRO\n"
    # Both CSV order and lexical stop ID order disagree with the return trip.
    files["feed/stop_times.txt"] += (
        "RETURN,09:17:00,09:17:00,S1,2\n"
        "RETURN,09:00:00,09:00:00,S2,1\n"
        "SLOW,10:00:00,10:00:00,S1,1\n"
        "SLOW,10:25:00,10:25:00,S2,2\n"
    )
    network, summary = parse_gtfs_lite_zip(_build_gtfs_zip(files))
    assert summary.edge_count == 3
    assert plan_trip("s1", "s2", network=network).total_duration_min == 8
    assert plan_trip("s2", "s1", network=network).total_duration_min == 17
    edges = get_station_catalog(network=network).edges
    assert len(edges) == 2
    metro = next(e for e in edges if e.line_id == "R_METRO")
    assert (metro.source, metro.target) == ("s1", "s2")
    assert (metro.duration_min, metro.reverse_duration_min) == (8, 17)


def test_gtfs_loop_takes_the_long_way_back_instead_of_inventing_a_shortcut() -> None:
    files = _sample_gtfs_files()
    files["feed/trips.txt"] += "LOOP,R_BUS\n"
    files["feed/stop_times.txt"] += (
        "LOOP,09:20:00,09:20:00,S3,1\n"
        "LOOP,09:25:00,09:25:00,S1,2\n"
    )
    network, _ = parse_gtfs_lite_zip(_build_gtfs_zip(files))
    assert plan_trip("s3", "s1", network=network).total_duration_min == 5
    for pref in ("fastest", "fewest_transfers", "lowest_fare"):
        plan = plan_trip("s1", "s3", preference=pref, network=network)
        assert plan.path_station_ids == ["s1", "s2", "s3"]
        assert plan.total_duration_min == 26


def test_sample_corridors_still_support_both_directions_with_delays() -> None:
    catalog = get_station_catalog()
    assert all(edge.reverse_duration_min == edge.duration_min for edge in catalog.edges)
    assert plan_trip("bopodi", "pcmc").total_duration_min == plan_trip("pcmc", "bopodi").total_duration_min


def test_parse_gtfs_rejects_missing_files_and_bad_zip() -> None:
    with pytest.raises(GtfsValidationError, match="not a valid ZIP"):
        parse_gtfs_lite_zip(b"not-a-zip")

    incomplete = _build_gtfs_zip({"stops.txt": "stop_id,stop_name,stop_lat,stop_lon\n"})
    with pytest.raises(GtfsValidationError, match="missing required file"):
        parse_gtfs_lite_zip(incomplete)

    oversized = b"0" * (MAX_GTFS_ZIP_BYTES + 1)
    with pytest.raises(GtfsValidationError) as exc_info:
        parse_gtfs_lite_zip(oversized)
    assert exc_info.value.status_code == 413


def test_parse_gtfs_rejects_decompression_bomb() -> None:
    # Highly compressible >10 MiB stop_times payload fits easily inside 2 MiB ZIP
    header = "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
    filler_row = "T1,08:00:00,08:00:00,S1,1\n"
    repeat_count = (MAX_GTFS_UNCOMPRESSED_BYTES // len(filler_row)) + 200
    huge_files = _sample_gtfs_files()
    huge_files["feed/stop_times.txt"] = header + (filler_row * repeat_count)
    payload = _build_gtfs_zip(huge_files)
    assert len(payload) < MAX_GTFS_ZIP_BYTES

    with pytest.raises(GtfsValidationError) as exc_info:
        parse_gtfs_lite_zip(payload)
    assert exc_info.value.status_code == 413


def test_gtfs_import_activate_and_reset_endpoints() -> None:
    client = TestClient(app)
    payload = _build_gtfs_zip(_sample_gtfs_files())

    preview = client.post(
        "/api/v1/gtfs/import",
        files={"feed": ("mini.zip", payload, "application/zip")},
        data={"activate": "false"},
    )
    assert preview.status_code == 200
    assert preview.json()["activated"] is False
    assert get_active_network().source_name == "illustrative_pune"

    activated = client.post(
        "/api/v1/gtfs/import",
        files={"feed": ("mini.zip", payload, "application/zip")},
        data={"activate": "true"},
    )
    assert activated.status_code == 200
    assert activated.json()["activated"] is True

    health = client.get("/health").json()
    assert health["network_source"] == "gtfs_lite:mini.zip"
    assert health["sample_data"] is False

    ask = client.post("/api/v1/ask", json={"query": "Alpha Terminal to Gamma Park"})
    assert ask.status_code == 200
    assert ask.json()["intent"] == "plan_trip"
    assert ask.json()["plan"]["total_duration_min"] == 26

    reset = client.post("/api/v1/gtfs/reset")
    assert reset.status_code == 200
    assert reset.json()["network_source"] == "illustrative_pune"
    assert reset.json()["station_count"] == 17
    reset_active_network()


def test_gtfs_handles_extra_columns_duplicate_routes_and_malformed_csv() -> None:
    files = _sample_gtfs_files()
    files["feed/stops.txt"] = (
        "stop_id,stop_name,stop_lat,stop_lon\n"
        "A1,A1,18.5200,73.8500,extra_col_val\n"
        "B2,Beta Junction,18.5300,73.8600\n"
    )
    files["feed/routes.txt"] = (
        "route_id,route_short_name,route_long_name,route_type\n"
        "R1,M9,Express Metro,1\n"
        "r1,M9B,Duplicate Case Route,1\n"
    )
    files["feed/trips.txt"] = "trip_id,route_id\nT1,R1\n"
    files["feed/stop_times.txt"] = (
        "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
        "T1,08:00:00,08:00:00,A1,1\n"
        "T1,08:05:00,08:05:00,B2,2\n"
    )
    network, summary = parse_gtfs_lite_zip(_build_gtfs_zip(files))
    assert summary.station_count == 2
    assert summary.line_count == 1
    assert summary.skipped_rows == 1
    assert any("route_id" in w for w in summary.warnings)

    # Oversized field triggers csv.Error -> clean GtfsValidationError(400)
    bad_files = _sample_gtfs_files()
    bad_files["feed/stops.txt"] = f"stop_id,stop_name,stop_lat,stop_lon\nS1,{'A' * 140_000},18.5,73.8\n"
    with pytest.raises(GtfsValidationError, match="malformed CSV"):
        parse_gtfs_lite_zip(_build_gtfs_zip(bad_files))
