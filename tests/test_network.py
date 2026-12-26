"""Tests for the illustrative Pune network and multi-criteria Dijkstra router."""

from __future__ import annotations

import pytest

from transitlens.network import (
    RouteNotFoundError,
    StationNotFoundError,
    get_alerts,
    get_station_catalog,
    plan_trip,
)


def test_fastest_vs_fewest_transfers_sppu_to_ramwadi() -> None:
    fastest = plan_trip("sppu", "ramwadi", preference="fastest", include_disruptions=False)
    fewest = plan_trip("sppu", "ramwadi", preference="fewest_transfers", include_disruptions=False)

    assert fastest.total_duration_min <= fewest.total_duration_min
    assert fewest.transfers < fastest.transfers
    assert fewest.total_fare_inr < fastest.total_fare_inr


def test_fastest_vs_fewest_transfers_kothrud_to_katraj() -> None:
    fastest = plan_trip("kothrud", "katraj", preference="fastest")
    fewest = plan_trip("kothrud", "katraj", preference="fewest_transfers")

    assert fastest.total_duration_min < fewest.total_duration_min
    assert fewest.transfers == 0
    assert fewest.steps[0].line_id == "B202"


def test_fastest_vs_lowest_fare_deccan_to_pune_station() -> None:
    fastest = plan_trip("deccan", "pune_station", preference="fastest", include_disruptions=False)
    cheapest = plan_trip("deccan", "pune_station", preference="lowest_fare", include_disruptions=False)

    assert fastest.steps[0].line_id == "M2"
    assert fastest.total_duration_min < cheapest.total_duration_min
    assert cheapest.total_fare_inr < fastest.total_fare_inr


def test_fastest_vs_lowest_fare_shivajinagar_to_swargate() -> None:
    fastest = plan_trip("shivajinagar", "swargate", preference="fastest", include_disruptions=False)
    cheapest = plan_trip("shivajinagar", "swargate", preference="lowest_fare", include_disruptions=False)

    assert fastest.steps[0].line_id == "M1"
    assert cheapest.total_fare_inr < fastest.total_fare_inr
    assert cheapest.total_fare_inr == 7
    assert [step.line_id for step in cheapest.steps] == ["WALK", "B303"]
    no_walk = plan_trip(
        "shivajinagar", "swargate", preference="lowest_fare", avoid_lines=["WALK"], include_disruptions=False
    )
    assert no_walk.total_fare_inr == 9
    assert [step.line_id for step in no_walk.steps] == ["B303"]


def test_step_totals_match_plan_invariants() -> None:
    plan = plan_trip("pcmc", "hadapsar", preference="fastest", include_disruptions=True)
    assert sum(step.duration_min + step.wait_min for step in plan.steps) == plan.total_duration_min
    assert sum(step.fare_inr for step in plan.steps) == plan.total_fare_inr
    assert plan.path_station_ids[0] == "pcmc"
    assert plan.path_station_ids[-1] == "hadapsar"
    assert len(plan.path_segments) == len(plan.path_station_ids) - 1
    assert plan.estimated_co2_saved_g > 0


def test_same_station_returns_zero_trip() -> None:
    plan = plan_trip("shivajinagar", "shivajinagar", language="en")
    assert plan.total_duration_min == 0
    assert plan.total_fare_inr == 0
    assert plan.transfers == 0
    assert plan.steps == []
    assert "already at" in plan.summary.lower()


def test_unknown_station_raises() -> None:
    with pytest.raises(StationNotFoundError):
        plan_trip("atlantis", "swargate")


def test_resolve_station_id_multilingual_and_min_length() -> None:
    from transitlens.network import resolve_station_id

    assert resolve_station_id("शिवाजीनगर") == "shivajinagar"
    assert resolve_station_id("सिव्हिल कोर्ट") == "civil_court"
    assert resolve_station_id("हडपसर") == "hadapsar"
    with pytest.raises(StationNotFoundError):
        resolve_station_id("a")
    with pytest.raises(StationNotFoundError):
        resolve_station_id("न")


def test_avoid_lines_drops_unknown_codes() -> None:
    plan = plan_trip("shivajinagar", "swargate", avoid_lines=["M1", "UNKNOWN_99"])
    assert plan.avoided_lines == ["M1"]
    assert "UNKNOWN_99" not in plan.avoided_lines


def test_avoid_lines_accepts_display_code_and_reroutes() -> None:
    avoided = plan_trip("shivajinagar", "swargate", avoid_lines=["M1", "303"])
    used_lines = {seg.line_id for seg in avoided.path_segments}
    assert "M1" not in used_lines
    assert "B303" not in used_lines
    assert "B202" in used_lines
    assert avoided.avoided_lines == ["B303", "M1"]


def test_avoid_all_lines_raises_route_not_found() -> None:
    with pytest.raises(RouteNotFoundError):
        plan_trip("pcmc", "ramwadi", avoid_lines=["M1", "M2", "B101", "B202", "B303", "WALK"])


def test_disruption_overlay_affects_duration_and_alerts() -> None:
    clear = plan_trip("civil_court", "pune_station", include_disruptions=False)
    disrupted = plan_trip("civil_court", "pune_station", include_disruptions=True)

    assert disrupted.total_duration_min > clear.total_duration_min
    assert len(disrupted.active_alerts) >= 1
    assert clear.active_alerts == []


def test_multilingual_plan_outputs_are_localized() -> None:
    en = plan_trip("shivajinagar", "kothrud", language="en")
    hi = plan_trip("shivajinagar", "kothrud", language="hi")
    mr = plan_trip("shivajinagar", "kothrud", language="mr")

    assert en.summary != hi.summary
    assert hi.summary != mr.summary
    assert "मिनट" in hi.summary
    assert "मिनिटे" in mr.summary
    assert en.steps[0].instruction != hi.steps[0].instruction
    assert hi.steps[0].instruction != mr.steps[0].instruction


def test_catalog_and_alerts_mark_sample_data() -> None:
    catalog = get_station_catalog(lang="en")
    alerts = get_alerts(lang="mr")

    assert catalog.sample_data is True
    assert len(catalog.stations) == 17
    assert any(edge.disrupted for edge in catalog.edges)
    assert alerts.sample_data is True
    assert len(alerts.alerts) >= 3
