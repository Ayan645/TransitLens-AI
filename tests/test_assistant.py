"""Tests for EN/HI/MR natural-language query parsing."""

from __future__ import annotations

from transitlens.assistant import answer_query, detect_language


def test_english_fastest_query_delegates_to_planner() -> None:
    resp = answer_query("Fastest route from Shivajinagar to Kothrud")
    assert resp.detected_language == "en"
    assert resp.intent == "plan_trip"
    assert resp.parsed_origin == "shivajinagar"
    assert resp.parsed_destination == "kothrud"
    assert resp.parsed_preference == "fastest"
    assert resp.plan is not None
    assert resp.plan.origin.id == "shivajinagar"
    assert resp.plan.destination.id == "kothrud"


def test_english_cheapest_and_reversed_order() -> None:
    fastest = answer_query("Fastest way to Pune Station from Deccan")
    resp = answer_query("Cheapest way to Pune Station from Deccan")
    assert resp.intent == "plan_trip"
    assert resp.parsed_origin == "deccan"
    assert resp.parsed_destination == "pune_station"
    assert resp.parsed_preference == "lowest_fare"
    assert resp.plan is not None
    assert fastest.plan is not None
    assert resp.plan.total_fare_inr < fastest.plan.total_fare_inr
    assert [step.line_id for step in resp.plan.steps] == ["WALK", "B101"]


def test_station_aliases_resolve() -> None:
    resp = answer_query("Direct route from Vanaz to Viman Nagar")
    assert resp.parsed_origin == "kothrud"
    assert resp.parsed_destination == "ramwadi"
    assert resp.parsed_preference == "fewest_transfers"
    assert resp.plan is not None


def test_hindi_query_detection_and_routing() -> None:
    query = "शिवाजीनगर से कोथरूड सबसे सस्ता रास्ता"
    assert detect_language(query) == "hi"
    resp = answer_query(query)
    assert resp.detected_language == "hi"
    assert resp.intent == "plan_trip"
    assert resp.parsed_origin == "shivajinagar"
    assert resp.parsed_destination == "kothrud"
    assert resp.parsed_preference == "lowest_fare"
    assert resp.plan is not None


def test_marathi_query_detection_and_routing() -> None:
    query = "कोथरूड ते कात्रज थेट मार्ग"
    assert detect_language(query) == "mr"
    resp = answer_query(query)
    assert resp.detected_language == "mr"
    assert resp.intent == "plan_trip"
    assert resp.parsed_origin == "kothrud"
    assert resp.parsed_destination == "katraj"
    assert resp.parsed_preference == "fewest_transfers"
    assert resp.plan is not None
    assert resp.plan.transfers == 0


def test_alerts_and_stations_intents() -> None:
    alerts = answer_query("Any delays or alerts right now?")
    assert alerts.intent == "service_alerts"
    assert len(alerts.alerts) >= 1

    stations = answer_query("List all stations")
    assert stations.intent == "list_stations"
    assert "17" in stations.explanation


def test_marathi_vs_hindi_disambiguation_regression() -> None:
    mr_queries = [
        "डेक्कन ते पुणे स्टेशन सर्वात स्वस्त मार्ग",
        "पुणे स्टेशन पासून हडपसर",
        "पुणे स्टेशन ते स्वारगेट",
        "कोथरूड ते कात्रज थेट मार्ग",
    ]
    for query in mr_queries:
        assert detect_language(query) == "mr", f"Expected mr for: {query}"

    hi_queries = [
        "शिवाजीनगर से कोथरूड सबसे तेज़ रास्ता",
        "डेक्कन से पुणे स्टेशन सबसे तेज रास्ता",
        "पुणे स्टेशन से सिविल कोर्ट",
        "अभी कोई अलर्ट या देरी है क्या?",
    ]
    for query in hi_queries:
        assert detect_language(query) == "hi", f"Expected hi for: {query}"


def test_incomplete_and_unknown_queries_return_suggestions() -> None:
    only_dest = answer_query("Fastest route to Swargate")
    assert only_dest.parsed_origin is None
    assert only_dest.parsed_destination == "swargate"
    assert only_dest.plan is None
    assert len(only_dest.suggestions) >= 1

    unknown = answer_query("Tell me a joke about trains")
    assert unknown.intent == "unknown"
    assert unknown.plan is None
    assert len(unknown.suggestions) >= 1
