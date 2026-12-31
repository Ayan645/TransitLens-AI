"""GTFS-lite ZIP feed importer for TransitLens-AI.

Parses standard GTFS-lite tables (`stops.txt`, `routes.txt`, `trips.txt`,
`stop_times.txt`) using Python's standard library only, with strict ZIP size,
decompression, and row limits to prevent resource exhaustion.
"""

from __future__ import annotations

import csv
import io
import math
import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass

from transitlens.models import (
    GtfsImportResponse,
    LocalizedText,
    Mode,
    Station,
    TransitLine,
)
from transitlens.network import TransitNetwork, build_adjacency

MAX_GTFS_ZIP_BYTES = 2 * 1024 * 1024  # 2 MiB compressed upload limit
MAX_GTFS_UNCOMPRESSED_BYTES = 10 * 1024 * 1024  # 10 MiB total uncompressed limit
MAX_GTFS_FILE_ROWS = 5000
REQUIRED_GTFS_FILES: tuple[str, ...] = (
    "stops.txt",
    "routes.txt",
    "trips.txt",
    "stop_times.txt",
)

_HEX_COLOR_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
_TIME_RE = re.compile(r"^(\d{1,3}):([0-5]\d):([0-5]\d)$")
_CANVAS_W = 820
_CANVAS_H = 500
_CANVAS_PAD = 45


class GtfsValidationError(ValueError):
    """Raised when an uploaded GTFS-lite archive is malformed or exceeds limits."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class _RawStop:
    stop_id: str
    name: str
    lat: float
    lon: float
    zone: str
    accessible: bool


@dataclass(frozen=True)
class _StopTimeEntry:
    stop_id: str
    sequence: int
    arrival_sec: int | None
    departure_sec: int | None


def _localized(text: str) -> LocalizedText:
    return LocalizedText(en=text, hi=text, mr=text)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two WGS84 points in kilometers."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    a = min(1.0, max(0.0, a))
    return 2 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _parse_gtfs_time_seconds(raw: str | None) -> int | None:
    """Parse GTFS HH:MM:SS (supporting >= 24:00:00 post-midnight schedules)."""
    if not raw:
        return None
    match = _TIME_RE.fullmatch(raw.strip())
    if not match:
        return None
    hours, minutes, seconds = int(match.group(1)), int(match.group(2)), int(match.group(3))
    return hours * 3600 + minutes * 60 + seconds


def _map_route_type(raw_type: str | None) -> Mode:
    """Map GTFS route_type integers to TransitLens-AI modes."""
    code = (raw_type or "").strip()
    if code in {"0", "1", "2", "12"}:
        return "metro"
    return "bus"


def _normalize_color(raw_color: str | None, mode: Mode) -> str:
    default = "#0891b2" if mode == "metro" else "#d97706"
    if not raw_color:
        return default
    match = _HEX_COLOR_RE.fullmatch(raw_color.strip())
    return f"#{match.group(1).lower()}" if match else default


def _read_bounded_csv_tables(zip_bytes: bytes) -> dict[str, list[dict[str, str]]]:
    """Extract required GTFS-lite CSV tables safely with zip-bomb protection."""
    if not zip_bytes:
        raise GtfsValidationError("Uploaded GTFS-lite archive is empty.", status_code=400)
    if len(zip_bytes) > MAX_GTFS_ZIP_BYTES:
        raise GtfsValidationError(
            f"GTFS-lite ZIP exceeds maximum allowed size of {MAX_GTFS_ZIP_BYTES // (1024 * 1024)} MB.",
            status_code=413,
        )

    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), mode="r")
    except zipfile.BadZipFile as exc:
        raise GtfsValidationError("Uploaded file is not a valid ZIP archive.", status_code=400) from exc

    with zf:
        selected: dict[str, zipfile.ZipInfo] = {}
        for info in zf.infolist():
            if info.is_dir():
                continue
            normalized_path = info.filename.replace("\\", "/")
            if normalized_path.startswith("__MACOSX/") or "/." in normalized_path:
                continue
            basename = normalized_path.rsplit("/", 1)[-1].lower()
            if basename in REQUIRED_GTFS_FILES:
                if basename in selected:
                    raise GtfsValidationError(
                        f"Archive contains duplicate '{basename}' files.",
                        status_code=400,
                    )
                selected[basename] = info

        missing = [name for name in REQUIRED_GTFS_FILES if name not in selected]
        if missing:
            raise GtfsValidationError(
                f"GTFS-lite archive is missing required file(s): {', '.join(missing)}.",
                status_code=400,
            )

        total_uncompressed = 0
        tables: dict[str, list[dict[str, str]]] = {}
        for name in REQUIRED_GTFS_FILES:
            info = selected[name]
            remaining = MAX_GTFS_UNCOMPRESSED_BYTES - total_uncompressed
            if remaining <= 0 or info.file_size > remaining:
                raise GtfsValidationError(
                    "GTFS-lite archive exceeds uncompressed size limit.",
                    status_code=413,
                )
            with zf.open(info, "r") as handle:
                raw_data = handle.read(remaining + 1)
            if len(raw_data) > remaining:
                raise GtfsValidationError(
                    "GTFS-lite archive exceeds uncompressed size limit.",
                    status_code=413,
                )
            total_uncompressed += len(raw_data)

            try:
                text = raw_data.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise GtfsValidationError(
                    f"GTFS file '{name}' must be UTF-8 encoded.",
                    status_code=400,
                ) from exc

            try:
                reader = csv.DictReader(io.StringIO(text))
                if not reader.fieldnames:
                    raise GtfsValidationError(f"GTFS file '{name}' has no header row.", status_code=400)
                rows: list[dict[str, str]] = []
                for row in reader:
                    if len(rows) >= MAX_GTFS_FILE_ROWS:
                        raise GtfsValidationError(
                            f"GTFS file '{name}' exceeds max row limit ({MAX_GTFS_FILE_ROWS}).",
                            status_code=413,
                        )
                    cleaned = {
                        k.strip(): (v.strip() if isinstance(v, str) else "")
                        for k, v in row.items()
                        if isinstance(k, str)
                    }
                    rows.append(cleaned)
            except csv.Error as exc:
                raise GtfsValidationError(
                    f"GTFS file '{name}' contains malformed CSV: {exc}",
                    status_code=400,
                ) from exc
            tables[name] = rows
    return tables


def _project_to_canvas(lat: float, lon: float, bounds: tuple[float, float, float, float]) -> tuple[int, int]:
    min_lat, max_lat, min_lon, max_lon = bounds
    if math.isclose(max_lon, min_lon):
        x = _CANVAS_W // 2
    else:
        ratio_x = (lon - min_lon) / (max_lon - min_lon)
        x = _CANVAS_PAD + round(ratio_x * (_CANVAS_W - 2 * _CANVAS_PAD))
    if math.isclose(max_lat, min_lat):
        y = _CANVAS_H // 2
    else:
        ratio_y = (max_lat - lat) / (max_lat - min_lat)
        y = _CANVAS_PAD + round(ratio_y * (_CANVAS_H - 2 * _CANVAS_PAD))
    return max(0, min(_CANVAS_W, x)), max(0, min(_CANVAS_H, y))


def parse_gtfs_lite_zip(
    zip_bytes: bytes,
    *,
    feed_name: str = "gtfs-lite.zip",
    activate: bool = False,
) -> tuple[TransitNetwork, GtfsImportResponse]:
    """Parse a GTFS-lite ZIP archive into a routable `TransitNetwork`."""
    safe_name = feed_name.replace("\\", "/").rsplit("/", 1)[-1][:80] or "gtfs-lite.zip"
    tables = _read_bounded_csv_tables(zip_bytes)
    warnings: list[str] = []
    skipped_rows = 0

    # 1. Parse stops.txt
    raw_stops: dict[str, _RawStop] = {}
    for row in tables["stops.txt"]:
        stop_id = row.get("stop_id", "").strip().lower()
        name = row.get("stop_name", "").strip()
        if not stop_id or not name:
            skipped_rows += 1
            continue
        try:
            lat = float(row.get("stop_lat", ""))
            lon = float(row.get("stop_lon", ""))
        except ValueError:
            skipped_rows += 1
            continue
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0) or math.isnan(lat) or math.isnan(lon):
            skipped_rows += 1
            continue
        zone = row.get("zone_id", "").strip() or "GTFS"
        accessible = row.get("wheelchair_boarding", "").strip() != "2"
        if stop_id in raw_stops:
            warnings.append(f"Duplicate stop_id '{stop_id}' encountered; kept first occurrence.")
            skipped_rows += 1
            continue
        raw_stops[stop_id] = _RawStop(
            stop_id=stop_id,
            name=name,
            lat=lat,
            lon=lon,
            zone=zone,
            accessible=accessible,
        )

    if not raw_stops:
        raise GtfsValidationError("No valid stops found in stops.txt.", status_code=400)

    # 2. Parse routes.txt
    lines: dict[str, TransitLine] = {}
    seen_route_keys: set[str] = set()
    for row in tables["routes.txt"]:
        route_id = row.get("route_id", "").strip()
        if not route_id:
            skipped_rows += 1
            continue
        route_key = route_id.lower()
        if route_key in seen_route_keys:
            warnings.append(f"Duplicate or case-colliding route_id '{route_id}'; kept first occurrence.")
            skipped_rows += 1
            continue
        seen_route_keys.add(route_key)
        short_name = row.get("route_short_name", "").strip()
        long_name = row.get("route_long_name", "").strip()
        code = (short_name or route_id)[:20]
        display_name = long_name or short_name or route_id
        mode = _map_route_type(row.get("route_type"))
        color = _normalize_color(row.get("route_color"), mode)
        lines[route_id] = TransitLine(
            id=route_id,
            code=code,
            names=_localized(display_name),
            mode=mode,
            color=color,
            headway_min=8 if mode == "metro" else 12,
            base_fare_inr=10 if mode == "metro" else 5,
            active=True,
        )

    if not lines:
        raise GtfsValidationError("No valid routes found in routes.txt.", status_code=400)

    # 3. Parse trips.txt
    trip_to_route: dict[str, str] = {}
    for row in tables["trips.txt"]:
        trip_id = row.get("trip_id", "").strip()
        route_id = row.get("route_id", "").strip()
        if not trip_id or route_id not in lines:
            skipped_rows += 1
            continue
        trip_to_route[trip_id] = route_id

    if not trip_to_route:
        raise GtfsValidationError("No trips matched valid routes in trips.txt.", status_code=400)

    # 4. Parse stop_times.txt
    trip_stops: dict[str, list[_StopTimeEntry]] = defaultdict(list)
    for row in tables["stop_times.txt"]:
        trip_id = row.get("trip_id", "").strip()
        stop_id = row.get("stop_id", "").strip().lower()
        if trip_id not in trip_to_route or stop_id not in raw_stops:
            skipped_rows += 1
            continue
        try:
            sequence = int(row.get("stop_sequence", ""))
        except ValueError:
            skipped_rows += 1
            continue
        arr = _parse_gtfs_time_seconds(row.get("arrival_time"))
        dep = _parse_gtfs_time_seconds(row.get("departure_time"))
        trip_stops[trip_id].append(
            _StopTimeEntry(stop_id=stop_id, sequence=sequence, arrival_sec=arr, departure_sec=dep)
        )

    # 5. Keep the fastest observation per route and ordered stop pair.
    best_segment: dict[tuple[str, str, str], tuple[int, float, int]] = {}
    station_lines: dict[str, set[str]] = defaultdict(set)
    warned_non_increasing_times = False

    for trip_id, entries in trip_stops.items():
        if len(entries) < 2:
            continue
        entries.sort(key=lambda item: item.sequence)
        route_id = trip_to_route[trip_id]
        line = lines[route_id]

        for prev_stop, next_stop in zip(entries, entries[1:]):
            if prev_stop.stop_id == next_stop.stop_id:
                continue
            station_lines[prev_stop.stop_id].add(route_id)
            station_lines[next_stop.stop_id].add(route_id)
            u, v = prev_stop.stop_id, next_stop.stop_id
            u_raw, v_raw = raw_stops[u], raw_stops[v]
            dist_km = max(0.1, round(_haversine_km(u_raw.lat, u_raw.lon, v_raw.lat, v_raw.lon), 1))

            start_sec = prev_stop.departure_sec if prev_stop.departure_sec is not None else prev_stop.arrival_sec
            end_sec = next_stop.arrival_sec if next_stop.arrival_sec is not None else next_stop.departure_sec
            if start_sec is not None and end_sec is not None and end_sec > start_sec:
                duration_min = max(1, round((end_sec - start_sec) / 60))
            else:
                if start_sec is not None and end_sec is not None and not warned_non_increasing_times:
                    warnings.append(
                        "Some stop_times rows had non-increasing timestamps; estimated duration from distance."
                    )
                    warned_non_increasing_times = True
                speed_kmh = 28.0 if line.mode == "metro" else 18.0
                duration_min = max(1, round((dist_km / speed_kmh) * 60))

            seg_fare = 5 if line.mode == "metro" else 2
            seg_key = (u, v, route_id)
            prev_best = best_segment.get(seg_key)
            if prev_best is None or duration_min < prev_best[0]:
                best_segment[seg_key] = (duration_min, dist_km, seg_fare)

    if not best_segment:
        raise GtfsValidationError(
            "No connected stop pairs could be derived from stop_times.txt.",
            status_code=400,
        )

    lats = [s.lat for s in raw_stops.values()]
    lons = [s.lon for s in raw_stops.values()]
    bounds = (min(lats), max(lats), min(lons), max(lons))

    stations: dict[str, Station] = {}
    for sid, raw in raw_stops.items():
        x, y = _project_to_canvas(raw.lat, raw.lon, bounds)
        stations[sid] = Station(
            id=sid,
            names=_localized(raw.name),
            zone=raw.zone,
            lat=raw.lat,
            lon=raw.lon,
            x=x,
            y=y,
            lines=sorted(station_lines.get(sid, set())),
            accessible=raw.accessible,
            aliases=[sid.replace("_", " ")],
        )

    segments: list[tuple[str, str, str, int, float, int]] = [
        (u, v, line_id, dur, dist, fare)
        for (u, v, line_id), (dur, dist, fare) in sorted(best_segment.items())
    ]
    adjacency = build_adjacency(stations, lines, segments, bidirectional=False)
    network = TransitNetwork(
        stations=stations,
        lines=lines,
        segments=segments,
        adjacency=adjacency,
        alerts=[],
        source_name=f"gtfs_lite:{safe_name}",
        sample_data=False,
    )

    summary = GtfsImportResponse(
        activated=activate,
        feed_name=safe_name,
        station_count=len(stations),
        line_count=len(lines),
        edge_count=len(segments),
        skipped_rows=skipped_rows,
        sample_stations=[s.names.en for s in list(stations.values())[:5]],
        sample_lines=[f"{ln.code} ({ln.names.en})" for ln in list(lines.values())[:5]],
        warnings=warnings,
    )
    return network, summary
