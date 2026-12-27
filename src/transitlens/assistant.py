"""Deterministic multilingual (EN/HI/MR) natural-language transit assistant."""

from __future__ import annotations

import re
import threading

from transitlens.models import AskResponse, Language, Preference, Station
from transitlens.multilingual import pref_label, t
from transitlens.network import (
    RouteNotFoundError,
    get_active_network,
    get_alerts,
    plan_trip,
)

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LEFT_BOUNDARY = r"(?<![A-Za-z0-9\u0900-\u097F])"
_RIGHT_BOUNDARY = r"(?![A-Za-z0-9\u0900-\u097F])"

_MR_MARKERS = (
    "ते",
    "पासून",
    "साठी",
    "स्वस्त",
    "जलद",
    "भाडे",
    "व्यत्यय",
    "स्थानक",
    "फलाट",
    "सर्वात",
    "वेगवान",
    "कमी",
    "कमीत कमी",
    "बदल",
    "माहिती",
    "थेट",
    "लवकर",
    "जावे",
    "द्या",
    "दाखवा",
)
_HI_MARKERS = (
    "से",
    "तक",
    "सबसे",
    "तेज़",
    "तेज",
    "सस्ता",
    "सस्ती",
    "किराया",
    "रास्ता",
    "बदलाव",
    "सीधा",
    "सीधे",
    "जल्दी",
    "अलर्ट",
    "बताओ",
    "दिखाओ",
    "कृपया",
    "अभी",
    "है",
    "क्या",
)

_LOWEST_FARE_TERMS = (
    "cheapest",
    "cheap",
    "lowest",
    "budget",
    "fare",
    "economical",
    "save money",
    "sasta",
    "sasti",
    "सस्ता",
    "सस्ती",
    "सबसे कम किराया",
    "कम किराया",
    "किराया",
    "स्वस्त",
    "कमी भाडे",
    "भाडे",
)
_FEWEST_TRANSFER_TERMS = (
    "fewest transfer",
    "fewer transfer",
    "least transfer",
    "no transfer",
    "direct",
    "single bus",
    "single metro",
    "without changing",
    "seedha",
    "सीधा",
    "सीधे",
    "कम बदलाव",
    "बदलाव नहीं",
    "थेट",
    "कमीत कमी बदल",
    "बदल नको",
)
_FASTEST_TERMS = (
    "fastest",
    "fast",
    "quickest",
    "quick",
    "urgent",
    "earliest",
    "jaldi",
    "तेज़",
    "तेज",
    "जल्दी",
    "जलद",
    "लवकर",
)

_ALERT_TERMS = (
    "alert",
    "alerts",
    "delay",
    "delayed",
    "disruption",
    "disruptions",
    "service status",
    "status",
    "देरी",
    "अलर्ट",
    "बाधा",
    "सूचना",
    "विलंब",
    "व्यत्यय",
)
_STATION_TERMS = (
    "list station",
    "all station",
    "which station",
    "network map",
    "stations",
    "स्टेशन सूची",
    "सभी स्टेशन",
    "स्थानके",
    "स्थानक यादी",
)

_SAMPLE_SUGGESTIONS: dict[Language, list[str]] = {
    "en": [
        "Fastest route from Shivajinagar to Kothrud",
        "Cheapest way from Deccan to Pune Station",
        "Direct route from Kothrud to Katraj",
        "Any delays or alerts right now?",
    ],
    "hi": [
        "शिवाजीनगर से कोथरूड सबसे तेज़ रास्ता",
        "डेक्कन से पुणे स्टेशन सबसे सस्ता रास्ता",
        "कोथरूड से कात्रज सीधा रास्ता",
        "अभी कोई अलर्ट या देरी है क्या?",
    ],
    "mr": [
        "शिवाजीनगर ते कोथरूड सर्वात जलद मार्ग",
        "डेक्कन ते पुणे स्टेशन सर्वात स्वस्त मार्ग",
        "कोथरूड ते कात्रज थेट मार्ग",
        "सध्या काही विलंब किंवा सूचना आहेत का?",
    ],
}


def _contains_term(text: str, term: str) -> bool:
    """Match a whole word or phrase across Latin and Devanagari scripts."""
    pattern = f"{_LEFT_BOUNDARY}{re.escape(term)}{_RIGHT_BOUNDARY}"
    return bool(re.search(pattern, text))


def detect_language(query: str, explicit: Language | None = None) -> Language:
    """Use explicit language override, else infer EN / HI / MR from script & whole tokens."""
    if explicit is not None:
        return explicit
    if not _DEVANAGARI_RE.search(query):
        return "en"
    mr_score = sum(1 for tok in _MR_MARKERS if _contains_term(query, tok))
    hi_score = sum(1 for tok in _HI_MARKERS if _contains_term(query, tok))
    return "mr" if mr_score > hi_score else "hi"


def _parse_preference(lowered: str) -> Preference:
    if any(_contains_term(lowered, term) for term in _LOWEST_FARE_TERMS):
        return "lowest_fare"
    if any(_contains_term(lowered, term) for term in _FEWEST_TRANSFER_TERMS):
        return "fewest_transfers"
    if any(_contains_term(lowered, term) for term in _FASTEST_TERMS):
        return "fastest"
    return "fastest"


def _build_station_patterns(stations: dict[str, Station]) -> list[tuple[str, str]]:
    """Build (lowercase_term, station_id) sorted longest-first for greedy matching."""
    pairs: set[tuple[str, str]] = set()
    for sid, station in stations.items():
        terms = [
            sid.replace("_", " "),
            station.names.en,
            station.names.hi,
            station.names.mr,
            *station.aliases,
        ]
        added_for_station = False
        for term in terms:
            cleaned = " ".join(term.strip().lower().replace("_", " ").replace("-", " ").split())
            if len(cleaned) >= 3:
                pairs.add((cleaned, sid))
                added_for_station = True
        if not added_for_station:
            fallback = " ".join(station.names.en.strip().lower().replace("_", " ").replace("-", " ").split())
            if fallback:
                pairs.add((fallback, sid))
    # Avoid ambiguous generic substrings overriding specific station names.
    return sorted(pairs, key=lambda item: len(item[0]), reverse=True)


_PATTERN_CACHE_LOCK = threading.RLock()
_PATTERN_CACHE: tuple[dict[str, Station], list[tuple[str, str]]] | None = None


def _get_station_patterns(stations: dict[str, Station]) -> list[tuple[str, str]]:
    global _PATTERN_CACHE
    with _PATTERN_CACHE_LOCK:
        if _PATTERN_CACHE is not None and _PATTERN_CACHE[0] is stations:
            return _PATTERN_CACHE[1]
        patterns = _build_station_patterns(stations)
        _PATTERN_CACHE = (stations, patterns)
        return patterns


def _extract_ordered_stations(
    query: str,
    stations: dict[str, Station] | None = None,
) -> list[tuple[int, int, str]]:
    """Find non-overlapping station mentions ordered left-to-right."""
    station_map = stations if stations is not None else get_active_network().stations
    normalized = " ".join(query.strip().lower().replace("_", " ").replace("-", " ").split())
    spans: list[tuple[int, int, str]] = []

    for term, sid in _get_station_patterns(station_map):
        pattern = f"{_LEFT_BOUNDARY}{re.escape(term)}{_RIGHT_BOUNDARY}"
        for match in re.finditer(pattern, normalized):
            start, end = match.span()
            if any(not (end <= s or start >= e) for s, e, _ in spans):
                continue
            spans.append((start, end, sid))

    spans.sort(key=lambda item: item[0])
    # Deduplicate consecutive identical station IDs (e.g., "SPPU University Circle").
    deduped: list[tuple[int, int, str]] = []
    for item in spans:
        if deduped and deduped[-1][2] == item[2]:
            continue
        deduped.append(item)
    return deduped


def _extract_origin_dest_override(query: str, matches: list[tuple[int, int, str]]) -> tuple[str | None, str | None]:
    """Handle 'to X from Y' reversed English word order as well as standard 'X to Y'."""
    if len(matches) >= 2:
        lowered = " ".join(query.strip().lower().replace("_", " ").replace("-", " ").split())
        first_start, _, first_id = matches[0]
        second_start, _, second_id = matches[1]
        before_first = lowered[:first_start].strip()
        between = lowered[matches[0][1] : second_start].strip()
        if before_first.endswith("to") and "from" in between:
            return second_id, first_id
        return first_id, second_id

    if len(matches) == 1:
        lowered = " ".join(query.strip().lower().replace("_", " ").replace("-", " ").split())
        start, _, only_id = matches[0]
        before_tokens = lowered[:start].strip().split()
        if before_tokens and before_tokens[-1] in ("from", "से", "पासून"):
            return only_id, None
        return None, only_id

    return None, None


def answer_query(
    query: str,
    *,
    language: Language | None = None,
    include_disruptions: bool = True,
) -> AskResponse:
    """Parse a natural-language query and delegate trip queries to Dijkstra routing."""
    net = get_active_network()
    clean_query = query.strip()
    lang = detect_language(clean_query, language)
    lowered = clean_query.lower()

    station_matches = _extract_ordered_stations(clean_query, net.stations)
    if not station_matches and any(_contains_term(lowered, term) for term in _ALERT_TERMS):
        alerts = get_alerts(lang, network=net).alerts
        return AskResponse(
            query=clean_query,
            detected_language=lang,
            intent="service_alerts",
            confidence=0.92,
            explanation=t(lang, "ask_alerts", count=len(alerts)),
            alerts=alerts,
            suggestions=_SAMPLE_SUGGESTIONS[lang],
            sample_data=net.sample_data,
        )

    if not station_matches and any(_contains_term(lowered, term) for term in _STATION_TERMS):
        return AskResponse(
            query=clean_query,
            detected_language=lang,
            intent="list_stations",
            confidence=0.88,
            explanation=t(lang, "ask_stations", count=len(net.stations)),
            suggestions=_SAMPLE_SUGGESTIONS[lang],
            sample_data=net.sample_data,
        )

    preference = _parse_preference(lowered)
    origin_id, dest_id = _extract_origin_dest_override(clean_query, station_matches)

    if origin_id and dest_id:
        try:
            plan = plan_trip(
                origin_id,
                dest_id,
                preference=preference,
                language=lang,
                include_disruptions=include_disruptions,
                network=net,
            )
            return AskResponse(
                query=clean_query,
                detected_language=lang,
                intent="plan_trip",
                confidence=0.95,
                explanation=t(
                    lang,
                    "ask_plan_ok",
                    pref=pref_label(lang, preference),
                    origin=plan.origin.name,
                    destination=plan.destination.name,
                ),
                parsed_origin=origin_id,
                parsed_destination=dest_id,
                parsed_preference=preference,
                plan=plan,
                alerts=plan.active_alerts,
                sample_data=net.sample_data,
            )
        except RouteNotFoundError as exc:
            return AskResponse(
                query=clean_query,
                detected_language=lang,
                intent="plan_trip",
                confidence=0.75,
                explanation=str(exc),
                parsed_origin=origin_id,
                parsed_destination=dest_id,
                parsed_preference=preference,
                suggestions=_SAMPLE_SUGGESTIONS[lang],
                sample_data=net.sample_data,
            )

    if dest_id and not origin_id:
        dest_name = net.stations[dest_id].names.get(lang)
        return AskResponse(
            query=clean_query,
            detected_language=lang,
            intent="plan_trip",
            confidence=0.55,
            explanation=t(lang, "ask_need_origin", destination=dest_name),
            parsed_destination=dest_id,
            parsed_preference=preference,
            suggestions=_SAMPLE_SUGGESTIONS[lang],
            sample_data=net.sample_data,
        )

    if origin_id and not dest_id:
        origin_name = net.stations[origin_id].names.get(lang)
        return AskResponse(
            query=clean_query,
            detected_language=lang,
            intent="plan_trip",
            confidence=0.55,
            explanation=t(lang, "ask_need_destination", origin=origin_name),
            parsed_origin=origin_id,
            parsed_preference=preference,
            suggestions=_SAMPLE_SUGGESTIONS[lang],
            sample_data=net.sample_data,
        )

    return AskResponse(
        query=clean_query,
        detected_language=lang,
        intent="unknown",
        confidence=0.15,
        explanation=t(lang, "ask_unknown"),
        suggestions=_SAMPLE_SUGGESTIONS[lang],
        sample_data=net.sample_data,
    )
