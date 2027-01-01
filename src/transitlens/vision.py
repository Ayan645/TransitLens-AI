"""Offline-first transit sign, timetable, and route-board analyzer.

Makes ZERO external network calls by default. Google Gemini Vision is only
invoked when BOTH `TRANSITLENS_ENABLE_GEMINI=1` and `GEMINI_API_KEY` are set.
"""

from __future__ import annotations

import base64
import json
import os
import re
import struct
from pathlib import Path

import httpx

from transitlens.models import Language, SignAnalysisResponse
from transitlens.multilingual import t
from transitlens.network import TransitNetwork, get_active_network, get_alerts

ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
    {"image/png", "image/jpeg", "image/webp"}
)
MAX_IMAGE_BYTES = 4 * 1024 * 1024  # 4 MiB hard cap
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"
DEFAULT_TIMEOUT_SECONDS = 8.0

_LINE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "M1": ("m1", "line 1", "metro 1", "purple", "पर्पल", "लाइन 1", "मार्गिका 1"),
    "M2": ("m2", "line 2", "metro 2", "aqua", "एक्वा", "अ‍ॅक्वा", "लाइन 2", "मार्गिका 2"),
    "B101": ("b101", "101", "pmpml 101", "bus 101", "बस 101"),
    "B202": ("b202", "202", "pmpml 202", "bus 202", "बस 202"),
    "B303": ("b303", "303", "pmpml 303", "bus 303", "बस 303"),
}

_LEFT_BOUNDARY = r"(?<![A-Za-z0-9\u0900-\u097F])"
_RIGHT_BOUNDARY = r"(?![A-Za-z0-9\u0900-\u097F])"
_GEMINI_MODEL_RE = re.compile(r"^[a-zA-Z0-9._-]+$")
_NULL_HINTS = frozenset({"", "null", "none", "n/a", "unknown"})

_PLATFORM_RE = re.compile(
    r"(?:platform|plat\.?|pf|प्लेटफॉर्म|प्लेटफ़ॉर्म|प्लेटफ\u093cॉर्म|फलाट)\s*[:#-]?\s*([0-9]+[a-zA-Z]?)",
    re.IGNORECASE,
)
_DIRECTION_PREFIX_RE = re.compile(
    r"(?:towards|toward|direction|bound\s+for|to)[ \t]+([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F -]{1,32})",
    re.IGNORECASE,
)
_DIRECTION_SUFFIX_RE = re.compile(
    r"([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F-]{1,32})\s+(?:की\s+ओर|कडे)",
)


class SignValidationError(ValueError):
    """Raised when uploaded sign input fails validation."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def is_gemini_enabled() -> bool:
    """Return True only when explicit opt-in flag and API key are both present."""
    flag = os.getenv("TRANSITLENS_ENABLE_GEMINI", "0").strip().lower()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return flag in {"1", "true", "yes"} and bool(api_key)


def _matches_magic_bytes(data: bytes, content_type: str) -> bool:
    if content_type == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/jpeg":
        return len(data) >= 3 and data[:3] == b"\xff\xd8\xff"
    if content_type == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def _read_image_dimensions(data: bytes, content_type: str) -> str | None:
    """Extract width x height without external imaging dependencies."""
    try:
        if content_type == "image/png" and len(data) >= 24 and data[12:16] == b"IHDR":
            width, height = struct.unpack(">II", data[16:24])
            return f"{width}x{height}"
        if content_type == "image/jpeg":
            i = 2
            while i + 9 <= len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                while i < len(data) and data[i] == 0xFF:
                    i += 1
                if i >= len(data):
                    break
                marker = data[i]
                i += 1
                if marker in {0x00, 0x01, 0xD8, 0xD9} or 0xD0 <= marker <= 0xD7:
                    continue
                if i + 2 > len(data):
                    break
                seg_len = struct.unpack(">H", data[i : i + 2])[0]
                if seg_len < 2 or i + seg_len > len(data):
                    break
                if marker in {0xC0, 0xC1, 0xC2} and seg_len >= 7 and i + 7 <= len(data):
                    height, width = struct.unpack(">HH", data[i + 3 : i + 7])
                    return f"{width}x{height}"
                i += seg_len
        if content_type == "image/webp" and len(data) >= 30:
            chunk = data[12:16]
            if chunk == b"VP8X":
                width = 1 + int.from_bytes(data[24:27], "little")
                height = 1 + int.from_bytes(data[27:30], "little")
                return f"{width}x{height}"
            if chunk == b"VP8L" and len(data) >= 25:
                bits = int.from_bytes(data[21:25], "little")
                width = (bits & 0x3FFF) + 1
                height = ((bits >> 14) & 0x3FFF) + 1
                return f"{width}x{height}"
            if chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
                width = int.from_bytes(data[26:28], "little") & 0x3FFF
                height = int.from_bytes(data[28:30], "little") & 0x3FFF
                return f"{width}x{height}"
    except (struct.error, ValueError):
        return None
    return None


def validate_sign_image(data: bytes, content_type: str | None) -> tuple[str, str | None]:
    """Validate uploaded image size, MIME type, and file signature."""
    if not data:
        raise SignValidationError("Uploaded image file is empty.", status_code=400)
    if len(data) > MAX_IMAGE_BYTES:
        raise SignValidationError(
            f"Image exceeds maximum allowed size of {MAX_IMAGE_BYTES // (1024 * 1024)} MB.",
            status_code=413,
        )
    normalized_type = (content_type or "").split(";", 1)[0].strip().lower()
    if normalized_type not in ALLOWED_CONTENT_TYPES:
        raise SignValidationError(
            "Unsupported media type. Upload a PNG, JPEG, or WEBP image.",
            status_code=415,
        )
    if not _matches_magic_bytes(data, normalized_type):
        raise SignValidationError(
            "Image content does not match the declared media type.",
            status_code=400,
        )
    return normalized_type, _read_image_dimensions(data, normalized_type)


def _contains_token(text: str, term: str) -> bool:
    pattern = f"{_LEFT_BOUNDARY}{re.escape(term)}{_RIGHT_BOUNDARY}"
    return bool(re.search(pattern, text))


def _clean_hint(value: object, max_len: int) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if cleaned.lower() in _NULL_HINTS:
        return None
    return cleaned[:max_len]


def _extract_sign_entities(
    text: str,
    language: Language,
    network: TransitNetwork | None = None,
) -> tuple[list[str], list[str], str | None, str | None]:
    """Extract lines, stations, platform, and direction hints deterministically."""
    net = network or get_active_network()
    lowered = f" {text.lower().replace('_', ' ').replace('-', ' ')} "

    detected_lines: list[str] = []
    for line_id, keywords in _LINE_KEYWORDS.items():
        if line_id in net.lines and any(_contains_token(lowered, kw) for kw in keywords):
            detected_lines.append(line_id)
    for line_id, line in net.lines.items():
        if line_id in detected_lines:
            continue
        candidates = (line_id.lower(), line.code.lower(), line.names.en.lower())
        if any(len(c) >= 2 and _contains_token(lowered, c) for c in candidates):
            detected_lines.append(line_id)

    detected_stations: list[str] = []
    for station in net.stations.values():
        tokens = [
            station.id.replace("_", " "),
            station.names.en,
            station.names.hi,
            station.names.mr,
            *station.aliases,
        ]
        if any(len(tok.strip()) >= 3 and _contains_token(lowered, tok.strip().lower()) for tok in tokens):
            detected_stations.append(station.names.get(language))

    platform_match = _PLATFORM_RE.search(text)
    platform_hint = f"Platform {platform_match.group(1).upper()}" if platform_match else None

    direction_match = _DIRECTION_SUFFIX_RE.search(text) or _DIRECTION_PREFIX_RE.search(text)
    direction_hint = direction_match.group(1).strip(" .,;:") if direction_match else None

    return detected_lines, detected_stations, platform_hint, direction_hint


def _call_gemini_vision(
    image_bytes: bytes,
    content_type: str,
    hint: str,
    language: Language,
) -> dict[str, object] | None:
    """Call Google Gemini generateContent endpoint if explicitly enabled."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    raw_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    model = raw_model if _GEMINI_MODEL_RE.fullmatch(raw_model) else DEFAULT_GEMINI_MODEL
    try:
        timeout = max(1.0, min(float(os.getenv("GEMINI_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)), 20.0))
    except ValueError:
        timeout = DEFAULT_TIMEOUT_SECONDS

    prompt = (
        "Read this transit sign, timetable, or route board and respond with JSON only: "
        '{"detected_lines": ["M1"|"M2"|"B101"|"B202"|"B303"], '
        '"detected_stations": ["station name"], '
        '"platform_hint": "Platform N or null", '
        '"direction_hint": "destination or null", '
        f'"summary": "one concise sentence in {language}"}}. '
        f"Optional user hint: {hint[:200]}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": content_type,
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }

    try:
        response = httpx.post(
            url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=timeout,
        )
        response.raise_for_status()
        body = response.json()
        raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_text)
        return parsed if isinstance(parsed, dict) else None
    except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError):
        return None


def analyze_sign(
    *,
    image_bytes: bytes | None = None,
    content_type: str | None = None,
    filename: str | None = None,
    hint: str = "",
    language: Language = "en",
) -> SignAnalysisResponse:
    """Analyze a transit sign image and/or text hint offline-first."""
    safe_filename = (
        filename.replace("\\", "/").rsplit("/", 1)[-1][:120] or None
        if filename
        else None
    )
    clean_hint = hint.strip()[:400]

    validated_type: str | None = None
    dimensions: str | None = None
    size_bytes: int | None = None

    if image_bytes is not None:
        validated_type, dimensions = validate_sign_image(image_bytes, content_type)
        size_bytes = len(image_bytes)
    elif not clean_hint:
        raise SignValidationError("Provide a transit sign image or a short text hint.", status_code=400)

    net = get_active_network()
    combined_text = "\n".join(
        part for part in (clean_hint, Path(safe_filename).stem if safe_filename else "") if part
    )
    detected_lines, detected_stations, platform_hint, direction_hint = _extract_sign_entities(
        combined_text, language, net
    )

    gemini_active = is_gemini_enabled()
    source: str = "offline_parser"
    warnings: list[str] = []
    summary: str | None = None

    if image_bytes is not None and validated_type is not None and gemini_active:
        gemini_result = _call_gemini_vision(image_bytes, validated_type, clean_hint, language)
        if gemini_result is not None:
            source = "gemini_vision"
            raw_lines = gemini_result.get("detected_lines")
            active_lines = net.lines
            if isinstance(raw_lines, list):
                valid_lines = [str(item).upper() for item in raw_lines if str(item).upper() in active_lines]
                if valid_lines:
                    detected_lines = list(dict.fromkeys([*detected_lines, *valid_lines]))
            raw_stations = gemini_result.get("detected_stations")
            if isinstance(raw_stations, list):
                extra_stations = [str(item).strip()[:80] for item in raw_stations if str(item).strip()]
                if extra_stations:
                    detected_stations = list(dict.fromkeys([*detected_stations, *extra_stations]))
            if not platform_hint:
                platform_hint = _clean_hint(gemini_result.get("platform_hint"), 60)
            if not direction_hint:
                direction_hint = _clean_hint(gemini_result.get("direction_hint"), 80)
            if isinstance(gemini_result.get("summary"), str) and gemini_result["summary"].strip():
                summary = gemini_result["summary"].strip()[:240]
        else:
            source = "offline_fallback"
            warnings.append(t(language, "sign_fallback_warning"))

    active_alerts = (
        get_alerts(language, line_ids=set(detected_lines), network=net).alerts
        if detected_lines
        else []
    )

    if summary is None:
        if detected_lines or detected_stations:
            summary = t(
                language,
                "sign_summary_found",
                lines=len(detected_lines),
                stations=len(detected_stations),
            )
        else:
            summary = t(language, "sign_summary_none")

    if active_alerts:
        advisory = t(language, "sign_advisory_alerts", count=len(active_alerts))
    elif detected_lines:
        advisory = t(language, "sign_advisory_clear")
    else:
        advisory = t(language, "sign_advisory_generic")

    return SignAnalysisResponse(
        source=source,  # type: ignore[arg-type]
        gemini_enabled=gemini_active,
        language=language,
        filename=safe_filename,
        content_type=validated_type,
        size_bytes=size_bytes,
        image_dimensions=dimensions,
        detected_lines=detected_lines,
        detected_stations=detected_stations,
        platform_hint=platform_hint,
        direction_hint=direction_hint,
        summary=summary,
        advisory=advisory,
        active_alerts=active_alerts,
        warnings=warnings,
        sample_data=net.sample_data,
    )
