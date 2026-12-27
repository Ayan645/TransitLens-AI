"""Unit and API tests for SQLite delay history and trip persistence."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from transitlens.app import app
from transitlens.models import DelayEventCreate
from transitlens.network import plan_trip
from transitlens.storage import TransitStore


def test_sqlite_store_delay_events_and_trip_history(tmp_path: Path) -> None:
    db_file = tmp_path / "transit.db"
    store = TransitStore(db_file)

    first = store.record_delay(
        DelayEventCreate(
            line_id="M2",
            source_station="civil_court",
            target_station="pune_station",
            delay_min=10,
            severity="moderate",
            reason="Signal check",
            source="simulated",
        )
    )
    second = store.record_delay(
        DelayEventCreate(
            line_id="M2",
            delay_min=4,
            severity="minor",
            reason="Door hold",
            source="user_report",
        )
    )
    store.record_delay(
        DelayEventCreate(
            line_id="B101",
            delay_min=12,
            severity="moderate",
            reason="Junction congestion",
        )
    )

    assert second.id > first.id
    m2_events = store.list_delays(line_id="m2")
    assert len(m2_events) == 2
    assert m2_events[0].id == second.id

    summaries = store.summarize_delays()
    by_line = {item.line_id: item for item in summaries}
    assert by_line["M2"].event_count == 2
    assert by_line["M2"].avg_delay_min == 7.0
    assert by_line["M2"].max_delay_min == 10
    assert by_line["B101"].event_count == 1

    # Re-open against the same SQLite file to verify persistence on disk
    reopened = TransitStore(db_file)
    assert len(reopened.list_delays()) == 3

    plan = plan_trip("shivajinagar", "kothrud")
    saved_trip = reopened.record_trip(plan)
    assert saved_trip.origin_id == "shivajinagar"
    assert saved_trip.destination_id == "kothrud"

    trips, total = reopened.list_trips(limit=10)
    assert total == 1
    assert trips[0].id == saved_trip.id
    assert reopened.clear_history() == 1
    assert reopened.list_trips()[1] == 0


def test_delay_and_history_endpoints() -> None:
    client = TestClient(app)

    bad_line = client.post(
        "/api/v1/delays",
        json={"line_id": "NOPE", "delay_min": 5, "reason": "Invalid line"},
    )
    assert bad_line.status_code == 404

    blank_reason = client.post(
        "/api/v1/delays",
        json={"line_id": "M2", "delay_min": 5, "reason": "   "},
    )
    assert blank_reason.status_code == 422

    created = client.post(
        "/api/v1/delays",
        json={
            "line_id": "101",
            "source_station": "SPPU",
            "target_station": "Shivajinagar",
            "delay_min": 9,
            "severity": "moderate",
            "reason": "Peak hour queue",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["line_id"] == "B101"
    assert body["source_station"] == "sppu"
    assert body["target_station"] == "shivajinagar"

    delays = client.get("/api/v1/delays?line_id=B101")
    assert delays.status_code == 200
    assert len(delays.json()["events"]) == 1
    assert delays.json()["summaries"][0]["avg_delay_min"] == 9.0

    # Planning a trip automatically persists into SQLite history
    plan_res = client.post(
        "/api/v1/plan",
        json={"origin": "pcmc", "destination": "swargate", "preference": "fastest"},
    )
    assert plan_res.status_code == 200

    history = client.get("/api/v1/history?limit=5")
    assert history.status_code == 200
    hist_json = history.json()
    assert hist_json["total_count"] >= 1
    assert hist_json["trips"][0]["origin_id"] == "pcmc"
    assert hist_json["trips"][0]["destination_id"] == "swargate"

    cleared = client.delete("/api/v1/history")
    assert cleared.status_code == 200
    assert cleared.json()["deleted"] >= 1
    assert client.get("/api/v1/history").json()["total_count"] == 0
