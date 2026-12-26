"""FastAPI application for TransitLens-AI."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from transitlens import __version__
from transitlens.assistant import answer_query
from transitlens.models import (
    SUPPORTED_LANGUAGES,
    AlertsResponse,
    AskRequest,
    AskResponse,
    HealthResponse,
    Language,
    SignAnalysisResponse,
    StationCatalogResponse,
    TripPlanRequest,
    TripPlanResponse,
)
from transitlens.network import (
    RouteNotFoundError,
    StationNotFoundError,
    get_alerts,
    get_station_catalog,
    plan_trip,
)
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
    return HealthResponse(
        status="ok",
        service="TransitLens-AI",
        version=__version__,
        offline_mode=not gemini_active,
        gemini_enabled=gemini_active,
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
        return plan_trip(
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
