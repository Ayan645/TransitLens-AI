"""Illustrative sample Pune urban transit network & multi-criteria Dijkstra router.

NOTE: All stations, travel times, fares, headways, and service alerts in this
module are *illustrative sample data* for offline demonstration only. They are
not live MahaMetro or PMPML schedules or official fares.
"""

from __future__ import annotations

import heapq
import threading
from dataclasses import dataclass, field

from transitlens.models import (
    AlertsResponse,
    DisruptionAlert,
    DisruptionAlertView,
    Edge,
    Language,
    LocalizedText,
    NetworkEdgeView,
    PathSegment,
    Preference,
    RouteStep,
    Station,
    StationCatalogResponse,
    StationView,
    TransitLine,
    TransitLineView,
    TripPlanResponse,
)
from transitlens.multilingual import mode_label, pref_label, t

WALK_LINE_ID = "WALK"
CO2_SAVED_G_PER_KM = 115  # Approximate grams saved vs solo petrol car (illustrative).


class StationNotFoundError(ValueError):
    """Raised when an origin or destination station cannot be resolved."""


class RouteNotFoundError(LookupError):
    """Raised when no valid path exists under the requested constraints."""


# --- Illustrative sample Pune stations (SVG canvas 820 x 500) ---
STATIONS: dict[str, Station] = {
    "pcmc": Station(
        id="pcmc",
        names=LocalizedText(en="PCMC", hi="पीसीएमसी", mr="पीसीएमसी"),
        zone="North",
        lat=18.6279,
        lon=73.8009,
        x=135,
        y=75,
        lines=["M1"],
        aliases=["pimpri", "chinchwad", "pimpri chinchwad", "पिंपरी", "चिंचवड"],
    ),
    "bopodi": Station(
        id="bopodi",
        names=LocalizedText(en="Bopodi", hi="बोपोडी", mr="बोपोडी"),
        zone="North",
        lat=18.5675,
        lon=73.8342,
        x=255,
        y=120,
        lines=["M1"],
        aliases=["bopdi", "बोपोडी"],
    ),
    "hinjewadi": Station(
        id="hinjewadi",
        names=LocalizedText(
            en="Hinjewadi IT Park", hi="हिंजवडी आईटी पार्क", mr="हिंजवडी आयटी पार्क"
        ),
        zone="West",
        lat=18.5913,
        lon=73.7389,
        x=80,
        y=195,
        lines=["B101"],
        aliases=["hinjawadi", "hinjewadi", "it park", "phase 1", "हिंजवडी"],
    ),
    "sppu": Station(
        id="sppu",
        names=LocalizedText(
            en="SPPU (University Circle)",
            hi="एसपीपीयू (यूनिवर्सिटी सर्कल)",
            mr="सा.फु.पु.वि. (विद्यापीठ चौक)",
        ),
        zone="West-Central",
        lat=18.5529,
        lon=73.8247,
        x=220,
        y=220,
        lines=["B101", "B303"],
        aliases=[
            "university",
            "sppu",
            "savitribai",
            "pune university",
            "university circle",
            "vidyapeeth",
            "विद्यापीठ",
            "यूनिवर्सिटी",
            "एसपीपीयू",
        ],
    ),
    "shivajinagar": Station(
        id="shivajinagar",
        names=LocalizedText(en="Shivajinagar", hi="शिवाजीनगर", mr="शिवाजीनगर"),
        zone="Central",
        lat=18.5314,
        lon=73.8446,
        x=350,
        y=205,
        lines=["M1", "B101", "B303", "WALK"],
        aliases=["shivaji nagar", "शिवाजीनगर", "शिवाजी नगर"],
    ),
    "civil_court": Station(
        id="civil_court",
        names=LocalizedText(en="Civil Court", hi="सिविल कोर्ट", mr="सिव्हिल कोर्ट"),
        zone="Central",
        lat=18.5301,
        lon=73.8515,
        x=425,
        y=255,
        lines=["M1", "M2"],
        aliases=["district court", "nyayalaya", "सिविल कोर्ट", "सिव्हिल कोर्ट"],
    ),
    "deccan": Station(
        id="deccan",
        names=LocalizedText(en="Deccan Gymkhana", hi="डेक्कन जिमखाना", mr="डेक्कन जिमखाना"),
        zone="West-Central",
        lat=18.5167,
        lon=73.8414,
        x=310,
        y=305,
        lines=["M2", "B202", "B303", "WALK"],
        aliases=["deccan", "gymkhana", "fc road", "jm road", "डेक्कन", "डेक्कन जिमखाना"],
    ),
    "nal_stop": Station(
        id="nal_stop",
        names=LocalizedText(en="Nal Stop", hi="नल स्टॉप", mr="नळ स्टॉप"),
        zone="West",
        lat=18.5063,
        lon=73.8299,
        x=210,
        y=330,
        lines=["M2", "B202"],
        aliases=["nalstop", "karve road", "नल स्टॉप", "नळ स्टॉप"],
    ),
    "kothrud": Station(
        id="kothrud",
        names=LocalizedText(en="Kothrud (Vanaz)", hi="कोथरूड (वनाज)", mr="कोथरूड (वनाझ)"),
        zone="West",
        lat=18.5074,
        lon=73.8077,
        x=95,
        y=350,
        lines=["M2", "B202"],
        aliases=["kothrud", "vanaz", "paud road", "कोथरूड", "वनाज", "वनाझ"],
    ),
    "pune_station": Station(
        id="pune_station",
        names=LocalizedText(en="Pune Station", hi="पुणे स्टेशन", mr="पुणे स्टेशन"),
        zone="Central",
        lat=18.5289,
        lon=73.8744,
        x=520,
        y=205,
        lines=["M2", "B101", "WALK"],
        aliases=["pune railway station", "railway station", "pune jn", "पुणे स्टेशन", "रेलवे स्टेशन"],
    ),
    "yerawada": Station(
        id="yerawada",
        names=LocalizedText(en="Yerawada", hi="येरवडा", mr="येरवडा"),
        zone="East",
        lat=18.5525,
        lon=73.8796,
        x=585,
        y=145,
        lines=["M2"],
        aliases=["yerwada", "येरवडा"],
    ),
    "kalyani_nagar": Station(
        id="kalyani_nagar",
        names=LocalizedText(en="Kalyani Nagar", hi="कल्याणी नगर", mr="कल्याणी नगर"),
        zone="East",
        lat=18.5463,
        lon=73.9033,
        x=670,
        y=110,
        lines=["M2"],
        aliases=["kalyaninagar", "कल्याणी नगर", "कल्याणीनगर"],
    ),
    "ramwadi": Station(
        id="ramwadi",
        names=LocalizedText(en="Ramwadi (Viman Nagar)", hi="रामवाडी (विमान नगर)", mr="रामवाडी (विमान नगर)"),
        zone="East",
        lat=18.5679,
        lon=73.9143,
        x=755,
        y=75,
        lines=["M2"],
        aliases=["viman nagar", "airport", "ramwadi", "रामवाडी", "विमान नगर"],
    ),
    "camp": Station(
        id="camp",
        names=LocalizedText(en="Camp (MG Road)", hi="कैंप (एमजी रोड)", mr="कॅम्प (एमजी रोड)"),
        zone="Central-East",
        lat=18.5142,
        lon=73.8805,
        x=565,
        y=295,
        lines=["B101", "WALK"],
        aliases=["mg road", "camp", "pulgate", "कैंप", "कॅम्प", "एमजी रोड"],
    ),
    "hadapsar": Station(
        id="hadapsar",
        names=LocalizedText(en="Hadapsar Gadital", hi="हडपसर गाडीतल", mr="हडपसर गाडीतळ"),
        zone="East",
        lat=18.5089,
        lon=73.9259,
        x=725,
        y=335,
        lines=["B101"],
        aliases=["hadapsar", "magarpatta", "gadital", "हडपसर", "मगरपट्टा"],
    ),
    "swargate": Station(
        id="swargate",
        names=LocalizedText(en="Swargate", hi="स्वारगेट", mr="स्वारगेट"),
        zone="South-Central",
        lat=18.5018,
        lon=73.8636,
        x=445,
        y=365,
        lines=["M1", "B202", "B303"],
        aliases=["swargate", "स्वारगेट"],
    ),
    "katraj": Station(
        id="katraj",
        names=LocalizedText(en="Katraj", hi="कात्रज", mr="कात्रज"),
        zone="South",
        lat=18.4575,
        lon=73.8677,
        x=465,
        y=450,
        lines=["B202", "B303"],
        aliases=["katraj", "कात्रज"],
    ),
}

LINES: dict[str, TransitLine] = {
    "M1": TransitLine(
        id="M1",
        code="M1",
        names=LocalizedText(
            en="Metro Line 1 (Purple)",
            hi="मेट्रो लाइन 1 (पर्पल)",
            mr="मेट्रो मार्गिका 1 (पर्पल)",
        ),
        mode="metro",
        color="#7c3aed",
        headway_min=6,
        base_fare_inr=10,
    ),
    "M2": TransitLine(
        id="M2",
        code="M2",
        names=LocalizedText(
            en="Metro Line 2 (Aqua)",
            hi="मेट्रो लाइन 2 (एक्वा)",
            mr="मेट्रो मार्गिका 2 (अ‍ॅक्वा)",
        ),
        mode="metro",
        color="#0891b2",
        headway_min=7,
        base_fare_inr=10,
    ),
    "B101": TransitLine(
        id="B101",
        code="101",
        names=LocalizedText(
            en="PMPML 101 (IT-East)",
            hi="पीएमपीएमएल 101 (आईटी-पूर्व)",
            mr="पीएमपीएमएल 101 (आयटी-पूर्व)",
        ),
        mode="bus",
        color="#d97706",
        headway_min=12,
        base_fare_inr=5,
    ),
    "B202": TransitLine(
        id="B202",
        code="202",
        names=LocalizedText(
            en="PMPML 202 (Kothrud-Katraj)",
            hi="पीएमपीएमएल 202 (कोथरूड-कात्रज)",
            mr="पीएमपीएमएल 202 (कोथरूड-कात्रज)",
        ),
        mode="bus",
        color="#16a34a",
        headway_min=10,
        base_fare_inr=5,
    ),
    "B303": TransitLine(
        id="B303",
        code="303",
        names=LocalizedText(
            en="PMPML 303 (SPPU-Katraj)",
            hi="पीएमपीएमएल 303 (एसपीपीयू-कात्रज)",
            mr="पीएमपीएमएल 303 (विद्यापीठ-कात्रज)",
        ),
        mode="bus",
        color="#e11d48",
        headway_min=14,
        base_fare_inr=5,
    ),
    WALK_LINE_ID: TransitLine(
        id=WALK_LINE_ID,
        code="WALK",
        names=LocalizedText(
            en="Walking Transfer",
            hi="पैदल संपर्क",
            mr="पायी जोडणी",
        ),
        mode="walk",
        color="#64748b",
        headway_min=0,
        base_fare_inr=0,
    ),
}

# Undirected segments expanded bidirectionally into ADJACENCY.
_SEGMENTS: list[tuple[str, str, str, int, float, int]] = [
    # Metro Line 1 (Purple): PCMC <-> Swargate
    ("pcmc", "bopodi", "M1", 7, 4.2, 5),
    ("bopodi", "shivajinagar", "M1", 6, 3.8, 5),
    ("shivajinagar", "civil_court", "M1", 3, 1.4, 5),
    ("civil_court", "swargate", "M1", 6, 3.4, 5),
    # Metro Line 2 (Aqua): Kothrud <-> Ramwadi
    ("kothrud", "nal_stop", "M2", 4, 2.6, 5),
    ("nal_stop", "deccan", "M2", 4, 1.8, 5),
    ("deccan", "civil_court", "M2", 4, 1.9, 5),
    ("civil_court", "pune_station", "M2", 5, 2.5, 5),
    ("pune_station", "yerawada", "M2", 6, 3.2, 5),
    ("yerawada", "kalyani_nagar", "M2", 4, 2.1, 5),
    ("kalyani_nagar", "ramwadi", "M2", 4, 2.0, 5),
    # PMPML 101: Hinjewadi <-> SPPU <-> Shivajinagar <-> Pune Station <-> Camp <-> Hadapsar
    ("hinjewadi", "sppu", "B101", 18, 9.5, 2),
    ("sppu", "shivajinagar", "B101", 8, 3.5, 2),
    ("shivajinagar", "pune_station", "B101", 13, 3.6, 2),
    ("pune_station", "camp", "B101", 9, 2.4, 2),
    ("camp", "hadapsar", "B101", 16, 6.8, 2),
    # PMPML 202: Kothrud <-> Nal Stop <-> Deccan <-> Swargate <-> Katraj
    ("kothrud", "nal_stop", "B202", 10, 2.6, 2),
    ("nal_stop", "deccan", "B202", 8, 1.8, 2),
    ("deccan", "swargate", "B202", 13, 3.3, 2),
    ("swargate", "katraj", "B202", 18, 5.4, 2),
    # PMPML 303: SPPU <-> Shivajinagar <-> Deccan <-> Swargate <-> Katraj
    ("sppu", "shivajinagar", "B303", 10, 3.5, 2),
    ("shivajinagar", "deccan", "B303", 9, 2.1, 2),
    ("deccan", "swargate", "B303", 12, 3.3, 2),
    ("swargate", "katraj", "B303", 17, 5.4, 2),
    # Walking transfers
    ("shivajinagar", "deccan", WALK_LINE_ID, 16, 1.3, 0),
    ("pune_station", "camp", WALK_LINE_ID, 14, 1.1, 0),
]

def build_adjacency(
    stations: dict[str, Station],
    lines: dict[str, TransitLine],
    segments: list[tuple[str, str, str, int, float, int]],
    *,
    bidirectional: bool = True,
) -> dict[str, list[Edge]]:
    """Only synthesize reverse edges for explicitly two-way corridors like the Pune sample."""
    adjacency: dict[str, list[Edge]] = {sid: [] for sid in stations}
    for u, v, line_id, dur, dist, fare in segments:
        if u not in stations or v not in stations or line_id not in lines:
            continue
        directions = ((u, v), (v, u)) if bidirectional else ((u, v),)
        for source, target in directions:
            adjacency[source].append(
                Edge(
                    source=source,
                    target=target,
                    line_id=line_id,
                    mode=lines[line_id].mode,
                    duration_min=dur,
                    distance_km=dist,
                    fare_inr=fare,
                )
            )
    return adjacency


ADJACENCY: dict[str, list[Edge]] = build_adjacency(STATIONS, LINES, _SEGMENTS)

# Simulated live disruption overlays (illustrative sample data)
ALERTS: list[DisruptionAlert] = [
    DisruptionAlert(
        id="alert-m2-signal",
        line_id="M2",
        line_code="M2",
        severity="moderate",
        delay_min=10,
        affected_edges=[("civil_court", "pune_station")],
        title=LocalizedText(
            en="Signal check near Pune Station (Sample)",
            hi="पुणे स्टेशन के पास सिग्नल जांच (नमूना)",
            mr="पुणे स्टेशनजवळ सिग्नल तपासणी (नमुना)",
        ),
        description=LocalizedText(
            en="Illustrative +10 min hold between Civil Court and Pune Station on Metro Line 2.",
            hi="मेट्रो लाइन 2 पर सिविल कोर्ट और पुणे स्टेशन के बीच अनुमानित +10 मिनट विलंब।",
            mr="मेट्रो मार्गिका 2 वर सिव्हिल कोर्ट आणि पुणे स्टेशनदरम्यान सुमारे +10 मिनिटे विलंब.",
        ),
    ),
    DisruptionAlert(
        id="alert-b101-traffic",
        line_id="B101",
        line_code="101",
        severity="minor",
        delay_min=8,
        affected_edges=[("hinjewadi", "sppu")],
        title=LocalizedText(
            en="Peak traffic on Hinjewadi corridor (Sample)",
            hi="हिंजवडी कॉरिडोर पर व्यस्त ट्रैफिक (नमूना)",
            mr="हिंजवडी मार्गावर गर्दीमुळे संथ वाहतूक (नमुना)",
        ),
        description=LocalizedText(
            en="Illustrative +8 min travel time for PMPML 101 between Hinjewadi IT Park and SPPU.",
            hi="हिंजवडी आईटी पार्क और एसपीपीयू के बीच बस 101 में अनुमानित +8 मिनट अतिरिक्त समय।",
            mr="हिंजवडी आयटी पार्क आणि विद्यापीठ चौकादरम्यान बस 101 ला सुमारे +8 मिनिटे जास्त वेळ.",
        ),
    ),
    DisruptionAlert(
        id="alert-b303-work",
        line_id="B303",
        line_code="303",
        severity="info",
        delay_min=4,
        affected_edges=[("deccan", "swargate")],
        title=LocalizedText(
            en="Minor lane diversion near Tilak Road (Sample)",
            hi="तिलक रोड के पास हल्का डायवर्जन (नमूना)",
            mr="टिळक रोडजवळ किरकोळ वाहतूक बदल (नमुना)",
        ),
        description=LocalizedText(
            en="Illustrative +4 min advisory on PMPML 303 between Deccan Gymkhana and Swargate.",
            hi="डेक्कन जिमखाना और स्वारगेट के बीच बस 303 पर अनुमानित +4 मिनट की सलाह।",
            mr="डेक्कन जिमखाना आणि स्वारगेटदरम्यान बस 303 साठी सुमारे +4 मिनिटे नमुना विलंब.",
        ),
    ),
]


@dataclass
class TransitNetwork:
    """In-memory transit graph + metadata (either illustrative Pune or imported GTFS-lite)."""

    stations: dict[str, Station]
    lines: dict[str, TransitLine]
    segments: list[tuple[str, str, str, int, float, int]]
    adjacency: dict[str, list[Edge]]
    alerts: list[DisruptionAlert] = field(default_factory=list)
    source_name: str = "illustrative_pune"
    sample_data: bool = True


DEFAULT_NETWORK = TransitNetwork(
    stations=STATIONS,
    lines=LINES,
    segments=_SEGMENTS,
    adjacency=ADJACENCY,
    alerts=ALERTS,
    source_name="illustrative_pune",
    sample_data=True,
)
_NETWORK_LOCK = threading.RLock()
_ACTIVE_NETWORK: TransitNetwork = DEFAULT_NETWORK


def get_active_network() -> TransitNetwork:
    """Return the currently active transit network."""
    with _NETWORK_LOCK:
        return _ACTIVE_NETWORK


def set_active_network(network: TransitNetwork) -> TransitNetwork:
    """Activate an imported transit network for API routing and catalog queries."""
    global _ACTIVE_NETWORK
    with _NETWORK_LOCK:
        _ACTIVE_NETWORK = network
        return _ACTIVE_NETWORK


def reset_active_network() -> TransitNetwork:
    """Restore the built-in illustrative Pune transit network."""
    return set_active_network(DEFAULT_NETWORK)


def _normalize_token(value: str) -> str:
    return " ".join(value.strip().lower().replace("_", " ").replace("-", " ").split())


def resolve_station_id(raw: str, network: TransitNetwork | None = None) -> str:
    """Resolve a station ID, localized name, or alias to a canonical station ID."""
    net = network or get_active_network()
    needle = _normalize_token(raw)
    if not needle:
        raise StationNotFoundError("Station name must not be empty.")
    if raw.strip().lower() in net.stations:
        return raw.strip().lower()

    for sid, station in net.stations.items():
        candidates = {
            _normalize_token(sid),
            _normalize_token(station.names.en),
            _normalize_token(station.names.hi),
            _normalize_token(station.names.mr),
            *(_normalize_token(a) for a in station.aliases),
        }
        if needle in candidates:
            return sid

    if len(needle) >= 3:
        for sid, station in net.stations.items():
            targets = (
                station.names.en,
                station.names.hi,
                station.names.mr,
                *station.aliases,
            )
            if any(needle in _normalize_token(target) for target in targets):
                return sid

    raise StationNotFoundError(f"Unknown station: {raw!r}")


def _normalize_avoid_lines(avoid_lines: list[str], network: TransitNetwork | None = None) -> set[str]:
    """Normalize valid line IDs or display codes (e.g., '101' -> 'B101', 'm1' -> 'M1')."""
    net = network or get_active_network()
    normalized: set[str] = set()
    code_to_id = {line.code.upper(): line_id for line_id, line in net.lines.items()}
    id_lookup = {line_id.upper(): line_id for line_id in net.lines}
    for raw in avoid_lines:
        token = raw.strip().upper()
        if not token:
            continue
        if token in id_lookup:
            normalized.add(id_lookup[token])
        elif token in code_to_id:
            normalized.add(code_to_id[token])
    return normalized


def _station_view(station: Station, lang: Language) -> StationView:
    return StationView(
        id=station.id,
        name=station.names.get(lang),
        names=station.names,
        zone=station.zone,
        lat=station.lat,
        lon=station.lon,
        x=station.x,
        y=station.y,
        lines=station.lines,
        accessible=station.accessible,
    )


def _alert_view(alert: DisruptionAlert, lang: Language) -> DisruptionAlertView:
    return DisruptionAlertView(
        id=alert.id,
        line_id=alert.line_id,
        line_code=alert.line_code,
        severity=alert.severity,
        delay_min=alert.delay_min,
        affected_edges=alert.affected_edges,
        title=alert.title.get(lang),
        description=alert.description.get(lang),
        active=alert.active,
        sample_data=alert.sample_data,
    )


def _edge_delay_map(
    include_disruptions: bool,
    network: TransitNetwork | None = None,
) -> dict[tuple[str, str, str], tuple[int, list[DisruptionAlert]]]:
    """Map (line_id, u, v) bidirectionally to (extra_delay_min, matching_alerts)."""
    net = network or get_active_network()
    result: dict[tuple[str, str, str], tuple[int, list[DisruptionAlert]]] = {}
    if not include_disruptions:
        return result
    for alert in net.alerts:
        if not alert.active:
            continue
        for u, v in alert.affected_edges:
            for a, b in ((u, v), (v, u)):
                key = (alert.line_id, a, b)
                prev_delay, prev_alerts = result.get(key, (0, []))
                result[key] = (prev_delay + alert.delay_min, [*prev_alerts, alert])
    return result


def get_station_catalog(
    lang: Language = "en",
    include_disruptions: bool = True,
    network: TransitNetwork | None = None,
) -> StationCatalogResponse:
    """Draw each corridor once per line, preserving both travel times when available."""
    net = network or get_active_network()
    delays = _edge_delay_map(include_disruptions, net)
    durations = {
        (edge.line_id, edge.source, edge.target): edge.duration_min
        for outgoing in net.adjacency.values()
        for edge in outgoing
    }
    seen: set[tuple[str, str, str]] = set()
    edge_views: list[NetworkEdgeView] = []
    for u, v, line_id, dur, dist, _fare in net.segments:
        key = (line_id, u, v)
        reverse = (line_id, v, u)
        if key in seen or reverse in seen:
            continue
        seen.add(key)
        line = net.lines[line_id]
        extra_delay = delays.get(key, (0, []))[0]
        reverse_duration = durations.get(reverse)
        if reverse_duration is not None:
            reverse_duration += delays.get(reverse, (0, []))[0]
        edge_views.append(
            NetworkEdgeView(
                source=u,
                target=v,
                line_id=line_id,
                line_code=line.code,
                mode=line.mode,
                color=line.color,
                duration_min=dur + extra_delay,
                reverse_duration_min=reverse_duration,
                distance_km=dist,
                disrupted=extra_delay > 0,
            )
        )

    return StationCatalogResponse(
        language=lang,
        stations=[_station_view(s, lang) for s in net.stations.values()],
        lines=[
            TransitLineView(
                id=line.id,
                code=line.code,
                name=line.names.get(lang),
                mode=line.mode,
                color=line.color,
                headway_min=line.headway_min,
                base_fare_inr=line.base_fare_inr,
                active=line.active,
            )
            for line in net.lines.values()
        ],
        edges=edge_views,
        sample_data=net.sample_data,
    )


def get_alerts(
    lang: Language = "en",
    line_ids: set[str] | None = None,
    network: TransitNetwork | None = None,
) -> AlertsResponse:
    """Return active simulated alerts, optionally filtered by line IDs."""
    net = network or get_active_network()
    alerts = [
        _alert_view(a, lang)
        for a in net.alerts
        if a.active and (line_ids is None or a.line_id in line_ids)
    ]
    return AlertsResponse(language=lang, alerts=alerts, sample_data=net.sample_data)


@dataclass(frozen=True)
class _TraversedEdge:
    edge: Edge
    wait_min: int
    fare_inc: int
    delay_min: int
    is_transfer: bool
    alerts: tuple[DisruptionAlert, ...]


def _objective_tuple(
    preference: Preference,
    total_time: int,
    transfers: int,
    total_fare: int,
    total_dist_tenths: int,
) -> tuple[int, int, int, int]:
    if preference == "fewest_transfers":
        return (transfers, total_time, total_fare, total_dist_tenths)
    if preference == "lowest_fare":
        return (total_fare, total_time, transfers, total_dist_tenths)
    return (total_time, transfers, total_fare, total_dist_tenths)


def _transfer_wait_min(line: TransitLine) -> int:
    return min(max(line.headway_min // 2, 2), 6)


def plan_trip(
    origin: str,
    destination: str,
    preference: Preference = "fastest",
    language: Language = "en",
    avoid_lines: list[str] | None = None,
    include_disruptions: bool = True,
    network: TransitNetwork | None = None,
) -> TripPlanResponse:
    """Run multi-criteria Dijkstra over the expanded (station, line, has_boarded) state graph."""
    net = network or get_active_network()
    origin_id = resolve_station_id(origin, net)
    dest_id = resolve_station_id(destination, net)
    avoided = _normalize_avoid_lines(avoid_lines or [], net)
    origin_view = _station_view(net.stations[origin_id], language)
    dest_view = _station_view(net.stations[dest_id], language)

    if origin_id == dest_id:
        return TripPlanResponse(
            origin=origin_view,
            destination=dest_view,
            preference=preference,
            language=language,
            total_duration_min=0,
            total_fare_inr=0,
            total_distance_km=0.0,
            transfers=0,
            estimated_co2_saved_g=0,
            summary=t(language, "same_station", station=origin_view.name),
            steps=[],
            path_station_ids=[origin_id],
            path_segments=[],
            active_alerts=[],
            avoided_lines=sorted(avoided),
            sample_data=net.sample_data,
        )

    delays = _edge_delay_map(include_disruptions, net)

    # State: (station_id, current_line_id_or_None, has_boarded_transit)
    State = tuple[str, str | None, bool]
    start: State = (origin_id, None, False)

    best_cost: dict[State, tuple[int, int, int, int]] = {start: (0, 0, 0, 0)}
    # Store raw accumulated metrics alongside state for exact reconstruction.
    best_metrics: dict[State, tuple[int, int, int, int]] = {start: (0, 0, 0, 0)}
    prev: dict[State, tuple[State, _TraversedEdge]] = {}

    counter = 0
    heap: list[tuple[tuple[int, int, int, int], int, State]] = [(best_cost[start], counter, start)]
    goal_state: State | None = None

    while heap:
        cost, _seq, state = heapq.heappop(heap)
        if cost != best_cost.get(state):
            continue
        station_id, current_line, has_boarded = state
        if station_id == dest_id:
            goal_state = state
            break

        total_time, transfers, total_fare, dist_tenths = best_metrics[state]

        for edge in net.adjacency[station_id]:
            if edge.line_id in avoided:
                continue

            extra_delay, edge_alerts = delays.get((edge.line_id, edge.source, edge.target), (0, []))
            if edge.mode == "walk":
                next_state: State = (edge.target, WALK_LINE_ID, has_boarded)
                wait_inc = 0
                fare_inc = 0
                transfer_inc = 0
                is_transfer = False
            else:
                line = net.lines[edge.line_id]
                is_new_boarding = current_line != edge.line_id
                is_transfer = has_boarded and is_new_boarding
                transfer_inc = 1 if is_transfer else 0
                fare_inc = (line.base_fare_inr if is_new_boarding else 0) + edge.fare_inr
                wait_inc = _transfer_wait_min(line) if is_transfer else 0
                next_state = (edge.target, edge.line_id, True)

            new_time = total_time + edge.duration_min + extra_delay + wait_inc
            new_transfers = transfers + transfer_inc
            new_fare = total_fare + fare_inc
            new_dist_tenths = dist_tenths + round(edge.distance_km * 10)

            new_cost = _objective_tuple(preference, new_time, new_transfers, new_fare, new_dist_tenths)
            if new_cost < best_cost.get(next_state, (10**9, 10**9, 10**9, 10**9)):
                best_cost[next_state] = new_cost
                best_metrics[next_state] = (new_time, new_transfers, new_fare, new_dist_tenths)
                prev[next_state] = (
                    state,
                    _TraversedEdge(
                        edge=edge,
                        wait_min=wait_inc,
                        fare_inc=fare_inc,
                        delay_min=extra_delay,
                        is_transfer=is_transfer,
                        alerts=tuple(edge_alerts),
                    ),
                )
                counter += 1
                heapq.heappush(heap, (new_cost, counter, next_state))

    if goal_state is None:
        raise RouteNotFoundError(
            t(
                language,
                "ask_no_route" if avoided else "no_service",
                origin=origin_view.name,
                destination=dest_view.name,
            )
        )

    # Reconstruct traversed edges from origin to destination.
    traversed: list[_TraversedEdge] = []
    cursor: State = goal_state
    while cursor in prev:
        parent, item = prev[cursor]
        traversed.append(item)
        cursor = parent
    traversed.reverse()

    # Group consecutive edges on the same line into human-friendly steps.
    grouped: list[list[_TraversedEdge]] = []
    for item in traversed:
        if grouped and grouped[-1][0].edge.line_id == item.edge.line_id:
            grouped[-1].append(item)
        else:
            grouped.append([item])

    steps: list[RouteStep] = []
    seen_alerts: dict[str, DisruptionAlert] = {}
    for idx, group in enumerate(grouped, start=1):
        first = group[0]
        last = group[-1]
        line = net.lines[first.edge.line_id]
        stop_ids = [first.edge.source, *(g.edge.target for g in group)]
        stop_names = [net.stations[sid].names.get(language) for sid in stop_ids]
        leg_wait = sum(g.wait_min for g in group)
        leg_delay = sum(g.delay_min for g in group)
        leg_duration = sum(g.edge.duration_min + g.delay_min for g in group)
        leg_distance = round(sum(g.edge.distance_km for g in group), 1)
        leg_fare = sum(g.fare_inc for g in group)

        for g in group:
            for alert in g.alerts:
                seen_alerts[alert.id] = alert

        if line.mode == "walk":
            kind = "walk"
            instruction = t(
                language,
                "walk_step",
                origin=stop_names[0],
                destination=stop_names[-1],
                distance=leg_distance,
                duration=leg_duration,
            )
        elif first.is_transfer:
            kind = "transfer"
            instruction = t(
                language,
                "transfer_step",
                line=line.names.get(language),
                mode=mode_label(language, line.mode),
                origin=stop_names[0],
                destination=stop_names[-1],
                wait=leg_wait,
                stops=len(group),
                duration=leg_duration,
                fare=leg_fare,
            )
        else:
            kind = "ride"
            instruction = t(
                language,
                "ride_step",
                line=line.names.get(language),
                mode=mode_label(language, line.mode),
                origin=stop_names[0],
                destination=stop_names[-1],
                stops=len(group),
                duration=leg_duration,
                fare=leg_fare,
            )

        if leg_delay > 0:
            instruction += t(language, "ride_step_delay", delay=leg_delay)

        steps.append(
            RouteStep(
                step_number=idx,
                kind=kind,
                mode=line.mode,
                line_id=line.id,
                line_code=line.code,
                line_name=line.names.get(language),
                line_color=line.color,
                from_station_id=first.edge.source,
                from_station_name=stop_names[0],
                to_station_id=last.edge.target,
                to_station_name=stop_names[-1],
                stops=stop_names,
                stop_count=len(group),
                duration_min=leg_duration,
                wait_min=leg_wait,
                distance_km=leg_distance,
                fare_inr=leg_fare,
                delay_min=leg_delay,
                instruction=instruction,
            )
        )

    total_time, total_transfers, total_fare, dist_tenths = best_metrics[goal_state]
    total_distance = round(dist_tenths / 10, 1)
    path_station_ids = [traversed[0].edge.source, *(item.edge.target for item in traversed)]
    path_segments = [
        PathSegment(
            source=item.edge.source,
            target=item.edge.target,
            line_id=item.edge.line_id,
            mode=item.edge.mode,
            color=net.lines[item.edge.line_id].color,
        )
        for item in traversed
    ]

    summary = t(
        language,
        "route_summary",
        pref=pref_label(language, preference),
        origin=origin_view.name,
        destination=dest_view.name,
        duration=total_time,
        fare=total_fare,
        transfers=total_transfers,
    )

    return TripPlanResponse(
        origin=origin_view,
        destination=dest_view,
        preference=preference,
        language=language,
        total_duration_min=total_time,
        total_fare_inr=total_fare,
        total_distance_km=total_distance,
        transfers=total_transfers,
        estimated_co2_saved_g=int(round(total_distance * CO2_SAVED_G_PER_KM)),
        summary=summary,
        steps=steps,
        path_station_ids=path_station_ids,
        path_segments=path_segments,
        active_alerts=[_alert_view(a, language) for a in seen_alerts.values()],
        avoided_lines=sorted(avoided),
        sample_data=net.sample_data,
    )
