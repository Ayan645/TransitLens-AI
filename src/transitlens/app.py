"""FastAPI application for TransitLens-AI."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from transitlens import __version__
from transitlens.assistant import answer_query
from transitlens.gtfs import (
    MAX_GTFS_ZIP_BYTES,
    GtfsValidationError,
    parse_gtfs_lite_zip,
)
from transitlens.models import (
    SUPPORTED_LANGUAGES,
    AlertsResponse,
    AskRequest,
    AskResponse,
    ClearHistoryResponse,
    DelayEventCreate,
    DelayEventRecord,
    DelayHistoryResponse,
    GtfsImportResponse,
    HealthResponse,
    Language,
    NetworkStatusResponse,
    SignAnalysisResponse,
    StationCatalogResponse,
    TripHistoryResponse,
    TripPlanRequest,
    TripPlanResponse,
)
from transitlens.network import (
    RouteNotFoundError,
    StationNotFoundError,
    TransitNetwork,
    get_active_network,
    get_alerts,
    get_station_catalog,
    plan_trip,
    reset_active_network,
    resolve_station_id,
    set_active_network,
)
from transitlens.storage import get_store
from transitlens.vision import (
    MAX_IMAGE_BYTES,
    SignValidationError,
    analyze_sign,
    is_gemini_enabled,
)

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="TransitLens-AI",
    version=__version__,
    description=(
        "Offline-first multimodal urban mobility assistant MVP using an illustrative "
        "sample Pune transit network (Metro + PMPML + walking transfers)."
    ),
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "img-src 'self' data: blob:; "
        "media-src 'self' blob:; "
        "style-src 'self'; "
        "script-src 'self'; "
        "connect-src 'self'; "
        "frame-ancestors 'none'"
    )
    return response


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health() -> HealthResponse:
    gemini_active = is_gemini_enabled()
    net = get_active_network()
    return HealthResponse(
        status="ok",
        service="TransitLens-AI",
        version=__version__,
        offline_mode=not gemini_active,
        gemini_enabled=gemini_active,
        sample_data=net.sample_data,
        network_source=net.source_name,
        supported_languages=list(SUPPORTED_LANGUAGES),
    )


@app.get("/api/v1/stations", response_model=StationCatalogResponse, tags=["transit"])
def list_stations(
    lang: Language = Query(default="en"),
    include_disruptions: bool = Query(default=True),
) -> StationCatalogResponse:
    return get_station_catalog(lang=lang, include_disruptions=include_disruptions)


@app.get("/api/v1/alerts", response_model=AlertsResponse, tags=["transit"])
def list_alerts(lang: Language = Query(default="en")) -> AlertsResponse:
    return get_alerts(lang=lang)


@app.post("/api/v1/plan", response_model=TripPlanResponse, tags=["routing"])
def create_trip_plan(payload: TripPlanRequest) -> TripPlanResponse:
    try:
        plan = plan_trip(
            origin=payload.origin,
            destination=payload.destination,
            preference=payload.preference,
            language=payload.language,
            avoid_lines=payload.avoid_lines,
            include_disruptions=payload.include_disruptions,
        )
    except StationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RouteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    get_store().record_trip(plan)
    return plan


@app.post("/api/v1/ask", response_model=AskResponse, tags=["assistant"])
def ask_assistant(payload: AskRequest) -> AskResponse:
    return answer_query(
        payload.query,
        language=payload.language,
        include_disruptions=payload.include_disruptions,
    )


@app.post("/api/v1/analyze-sign", response_model=SignAnalysisResponse, tags=["vision"])
async def analyze_transit_sign(
    image: UploadFile | None = File(default=None),
    hint: str = Form(default="", max_length=400),
    language: Language = Form(default="en"),
) -> SignAnalysisResponse:
    image_bytes: bytes | None = None
    content_type: str | None = None
    filename: str | None = None

    if image is not None:
        raw_bytes = await image.read(MAX_IMAGE_BYTES + 1)
        if raw_bytes or image.filename:
            image_bytes = raw_bytes
            content_type = image.content_type
            filename = image.filename
        elif not hint.strip():
            raise HTTPException(
                status_code=400,
                detail="Provide a transit sign image or a short text hint.",
            )

    try:
        return analyze_sign(
            image_bytes=image_bytes,
            content_type=content_type,
            filename=filename,
            hint=hint,
            language=language,
        )
    except SignValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def _resolve_line_id(raw_line: str, network: TransitNetwork | None = None) -> str:
    net = network or get_active_network()
    token = raw_line.strip().upper()
    for line_id, line in net.lines.items():
        if line_id.upper() == token or line.code.upper() == token:
            return line_id
    raise HTTPException(status_code=404, detail=f"Unknown transit line: {raw_line!r}")


@app.post("/api/v1/delays", response_model=DelayEventRecord, status_code=201, tags=["history"])
def create_delay_event(payload: DelayEventCreate) -> DelayEventRecord:
    net = get_active_network()
    canonical_line = _resolve_line_id(payload.line_id, net)
    source_station = None
    target_station = None
    try:
        if payload.source_station and payload.source_station.strip():
            source_station = resolve_station_id(payload.source_station, net)
        if payload.target_station and payload.target_station.strip():
            target_station = resolve_station_id(payload.target_station, net)
    except StationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    normalized_payload = payload.model_copy(
        update={
            "source_station": source_station,
            "target_station": target_station,
        }
    )
    return get_store().record_delay(normalized_payload, line_id=canonical_line)


@app.get("/api/v1/delays", response_model=DelayHistoryResponse, tags=["history"])
def list_delay_history(
    line_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> DelayHistoryResponse:
    net = get_active_network()
    canonical_line: str | None = None
    if line_id is not None and line_id.strip():
        canonical_line = _resolve_line_id(line_id, net)
    store = get_store()
    return DelayHistoryResponse(
        events=store.list_delays(line_id=canonical_line, limit=limit),
        summaries=store.summarize_delays(line_id=canonical_line),
    )


@app.get("/api/v1/history", response_model=TripHistoryResponse, tags=["history"])
def list_trip_history(limit: int = Query(default=20, ge=1, le=100)) -> TripHistoryResponse:
    trips, total_count = get_store().list_trips(limit=limit)
    return TripHistoryResponse(trips=trips, total_count=total_count)


@app.delete("/api/v1/history", response_model=ClearHistoryResponse, tags=["history"])
def delete_trip_history() -> ClearHistoryResponse:
    deleted = get_store().clear_history()
    return ClearHistoryResponse(deleted=deleted)


@app.post("/api/v1/gtfs/import", response_model=GtfsImportResponse, tags=["gtfs"])
async def import_gtfs_feed(
    feed: UploadFile = File(...),
    activate: bool = Form(default=False),
) -> GtfsImportResponse:
    raw_bytes = await feed.read(MAX_GTFS_ZIP_BYTES + 1)
    try:
        network, summary = parse_gtfs_lite_zip(
            raw_bytes,
            feed_name=feed.filename or "gtfs-lite.zip",
            activate=activate,
        )
    except GtfsValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if activate:
        set_active_network(network)
    return summary


@app.post("/api/v1/gtfs/reset", response_model=NetworkStatusResponse, tags=["gtfs"])
def reset_gtfs_feed() -> NetworkStatusResponse:
    net = reset_active_network()
    return NetworkStatusResponse(
        network_source=net.source_name,
        sample_data=net.sample_data,
        station_count=len(net.stations),
        line_count=len(net.lines),
        edge_count=len(net.segments),
    )
