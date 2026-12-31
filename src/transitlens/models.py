"""Pydantic v2 data models for TransitLens-AI."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Language = Literal["en", "hi", "mr"]
Preference = Literal["fastest", "fewest_transfers", "lowest_fare"]
Mode = Literal["metro", "bus", "walk"]
Severity = Literal["info", "minor", "moderate", "major"]
StepKind = Literal["ride", "transfer", "walk"]

SUPPORTED_LANGUAGES: tuple[Language, ...] = ("en", "hi", "mr")


class LocalizedText(BaseModel):
    """Text translated across supported languages."""

    model_config = ConfigDict(frozen=True)

    en: str
    hi: str
    mr: str

    def get(self, lang: Language) -> str:
        return getattr(self, lang, self.en)


class Station(BaseModel):
    """Static station node in the illustrative transit network."""

    model_config = ConfigDict(frozen=True)

    id: str
    names: LocalizedText
    zone: str
    lat: float
    lon: float
    x: int = Field(ge=0, le=820)
    y: int = Field(ge=0, le=500)
    lines: list[str]
    accessible: bool = True
    aliases: list[str] = Field(default_factory=list)


class StationView(BaseModel):
    """Localized station representation returned by the API."""

    id: str
    name: str
    names: LocalizedText
    zone: str
    lat: float
    lon: float
    x: int
    y: int
    lines: list[str]
    accessible: bool


class TransitLine(BaseModel):
    """Transit line or walking corridor metadata."""

    model_config = ConfigDict(frozen=True)

    id: str
    code: str
    names: LocalizedText
    mode: Mode
    color: str
    headway_min: int = Field(ge=0)
    base_fare_inr: int = Field(ge=0)
    active: bool = True


class TransitLineView(BaseModel):
    """Localized transit line summary returned by the API."""

    id: str
    code: str
    name: str
    mode: Mode
    color: str
    headway_min: int
    base_fare_inr: int
    active: bool


class Edge(BaseModel):
    """Directed edge between two adjacent stations on a line."""

    model_config = ConfigDict(frozen=True)

    source: str
    target: str
    line_id: str
    mode: Mode
    duration_min: int = Field(gt=0)
    distance_km: float = Field(gt=0)
    fare_inr: int = Field(ge=0)


class NetworkEdgeView(BaseModel):
    """One map corridor. A null reverse duration means service runs only from source to target."""

    source: str
    target: str
    line_id: str
    line_code: str
    mode: Mode
    color: str
    duration_min: int
    reverse_duration_min: int | None = Field(default=None, gt=0)
    distance_km: float
    disrupted: bool = False


class DisruptionAlert(BaseModel):
    """Simulated live service disruption overlay."""

    model_config = ConfigDict(frozen=True)

    id: str
    line_id: str
    line_code: str
    severity: Severity
    delay_min: int = Field(ge=0)
    affected_edges: list[tuple[str, str]]
    title: LocalizedText
    description: LocalizedText
    active: bool = True
    sample_data: bool = True


class DisruptionAlertView(BaseModel):
    """Localized disruption alert for API responses."""

    id: str
    line_id: str
    line_code: str
    severity: Severity
    delay_min: int
    affected_edges: list[tuple[str, str]]
    title: str
    description: str
    active: bool
    sample_data: bool = True


class RouteStep(BaseModel):
    """Single leg of a multimodal itinerary."""

    step_number: int = Field(ge=1)
    kind: StepKind
    mode: Mode
    line_id: str | None = None
    line_code: str | None = None
    line_name: str | None = None
    line_color: str | None = None
    from_station_id: str
    from_station_name: str
    to_station_id: str
    to_station_name: str
    stops: list[str]
    stop_count: int = Field(ge=0)
    duration_min: int = Field(ge=0)
    wait_min: int = Field(ge=0)
    distance_km: float = Field(ge=0)
    fare_inr: int = Field(ge=0)
    delay_min: int = Field(ge=0, default=0)
    instruction: str


class PathSegment(BaseModel):
    """Individual highlighted segment for the SVG map."""

    source: str
    target: str
    line_id: str
    mode: Mode
    color: str


class TripPlanRequest(BaseModel):
    """Request payload for multimodal trip planning."""

    origin: str = Field(min_length=1, max_length=100)
    destination: str = Field(min_length=1, max_length=100)
    preference: Preference = "fastest"
    language: Language = "en"
    avoid_lines: list[str] = Field(default_factory=list, max_length=20)
    include_disruptions: bool = True


class TripPlanResponse(BaseModel):
    """Structured multimodal trip itinerary."""

    origin: StationView
    destination: StationView
    preference: Preference
    language: Language
    total_duration_min: int = Field(ge=0)
    total_fare_inr: int = Field(ge=0)
    total_distance_km: float = Field(ge=0)
    transfers: int = Field(ge=0)
    estimated_co2_saved_g: int = Field(ge=0)
    summary: str
    steps: list[RouteStep]
    path_station_ids: list[str]
    path_segments: list[PathSegment]
    active_alerts: list[DisruptionAlertView]
    avoided_lines: list[str]
    sample_data: bool = True


class AskRequest(BaseModel):
    """Natural-language mobility query request."""

    query: str = Field(min_length=1, max_length=400)
    language: Language | None = None
    include_disruptions: bool = True


class AskResponse(BaseModel):
    """Structured natural-language assistant reply."""

    query: str
    detected_language: Language
    intent: Literal["plan_trip", "service_alerts", "list_stations", "unknown"]
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str
    parsed_origin: str | None = None
    parsed_destination: str | None = None
    parsed_preference: Preference | None = None
    plan: TripPlanResponse | None = None
    alerts: list[DisruptionAlertView] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    sample_data: bool = True


class SignAnalysisResponse(BaseModel):
    """Structured transit sign, timetable, or route-board analysis result."""

    source: Literal["offline_parser", "gemini_vision", "offline_fallback"]
    gemini_enabled: bool
    language: Language
    filename: str | None = None
    content_type: str | None = None
    size_bytes: int | None = None
    image_dimensions: str | None = None
    detected_lines: list[str] = Field(default_factory=list)
    detected_stations: list[str] = Field(default_factory=list)
    platform_hint: str | None = None
    direction_hint: str | None = None
    summary: str
    advisory: str
    active_alerts: list[DisruptionAlertView] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    sample_data: bool = True


class StationCatalogResponse(BaseModel):
    """Stations, lines, and edges for initializing the UI."""

    language: Language
    stations: list[StationView]
    lines: list[TransitLineView]
    edges: list[NetworkEdgeView]
    sample_data: bool = True


class AlertsResponse(BaseModel):
    """Active simulated disruptions response."""

    language: Language
    alerts: list[DisruptionAlertView]
    sample_data: bool = True


class HealthResponse(BaseModel):
    """Service health and capability status."""

    status: Literal["ok"]
    service: str
    version: str
    offline_mode: bool
    gemini_enabled: bool
    sample_data: bool = True
    network_source: str = "illustrative_pune"
    supported_languages: list[Language]


class DelayEventCreate(BaseModel):
    """Payload to record an observed or simulated line delay event."""

    line_id: str = Field(min_length=1, max_length=40)
    source_station: str | None = Field(default=None, max_length=80)
    target_station: str | None = Field(default=None, max_length=80)
    delay_min: int = Field(ge=0, le=180)
    severity: Severity = "minor"
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
    source: Literal["user_report", "simulated", "gtfs_rt"] = "user_report"


class DelayEventRecord(BaseModel):
    """Persisted delay event stored in SQLite."""

    id: int
    line_id: str
    source_station: str | None = None
    target_station: str | None = None
    delay_min: int
    severity: Severity
    reason: str
    source: str
    recorded_at: str


class LineDelaySummary(BaseModel):
    """Aggregated delay statistics per transit line."""

    line_id: str
    event_count: int
    avg_delay_min: float
    max_delay_min: int
    latest_recorded_at: str


class DelayHistoryResponse(BaseModel):
    """Delay event log and per-line aggregates."""

    events: list[DelayEventRecord]
    summaries: list[LineDelaySummary]


class TripHistoryRecord(BaseModel):
    """Persisted route planning record stored in SQLite."""

    id: int
    origin_id: str
    origin_name: str
    destination_id: str
    destination_name: str
    preference: Preference
    language: Language
    total_duration_min: int
    total_fare_inr: int
    transfers: int
    created_at: str


class TripHistoryResponse(BaseModel):
    """Recent trip plan history response."""

    trips: list[TripHistoryRecord]
    total_count: int


class ClearHistoryResponse(BaseModel):
    """Result of clearing persisted trip history."""

    deleted: int


class GtfsImportResponse(BaseModel):
    """Summary of an imported GTFS-lite ZIP feed."""

    activated: bool
    feed_name: str
    station_count: int
    line_count: int
    edge_count: int
    skipped_rows: int
    sample_stations: list[str]
    sample_lines: list[str]
    warnings: list[str] = Field(default_factory=list)


class NetworkStatusResponse(BaseModel):
    """Current active transit network metadata."""

    network_source: str
    sample_data: bool
    station_count: int
    line_count: int
    edge_count: int
