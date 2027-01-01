"""Tests for offline-first transit sign validation and optional Gemini hook."""

from __future__ import annotations

import struct
import zlib

import httpx
import pytest

from transitlens import vision


def make_png(width: int = 16, height: int = 12) -> bytes:
    """Create a minimal valid PNG binary with no external imaging dependency."""

    def chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x00\x80\xff" * width for _ in range(height))
    idat = zlib.compress(raw)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def test_offline_sign_analysis_extracts_entities_and_alerts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TRANSITLENS_ENABLE_GEMINI", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    png = make_png(32, 24)
    result = vision.analyze_sign(
        image_bytes=png,
        content_type="image/png",
        filename="platform_board.png",
        hint="M2 Platform 2 towards Ramwadi from Civil Court",
        language="en",
    )

    assert result.source == "offline_parser"
    assert result.gemini_enabled is False
    assert result.image_dimensions == "32x24"
    assert "M2" in result.detected_lines
    assert result.platform_hint == "Platform 2"
    assert result.direction_hint == "Ramwadi from Civil Court" or "Ramwadi" in (result.direction_hint or "")
    assert any("Ramwadi" in s for s in result.detected_stations)
    assert len(result.active_alerts) >= 1


def test_hi_mr_postposition_direction_and_campus_boundary() -> None:
    hi = vision.analyze_sign(hint="M2 प्लेटफ़ॉर्म 1 रामवाडी की ओर", language="hi")
    assert "M2" in hi.detected_lines
    assert hi.platform_hint == "Platform 1"
    assert hi.direction_hint == "रामवाडी"

    mr = vision.analyze_sign(hint="फलाट 3 कात्रज कडे", language="mr")
    assert mr.platform_hint == "Platform 3"
    assert mr.direction_hint == "कात्रज"

    campus = vision.analyze_sign(hint="SPPU campus shuttle", language="en")
    assert any("SPPU" in st for st in campus.detected_stations)
    assert not any("Camp" in st for st in campus.detected_stations)


def test_jpeg_and_lossy_webp_dimension_parsing() -> None:
    minimal_jpeg = (
        b"\xff\xd8"
        b"\xff\xc0"
        + struct.pack(">HBHH", 7, 8, 240, 320)
    )
    assert vision.validate_sign_image(minimal_jpeg, "image/jpeg") == ("image/jpeg", "320x240")

    filled_jpeg = (
        b"\xff\xd8"
        b"\xff\x01"  # TEM marker
        b"\xff\xff\xff\xc0"  # fill bytes before SOF0
        + struct.pack(">HBHH", 7, 8, 120, 160)
    )
    assert vision.validate_sign_image(filled_jpeg, "image/jpeg") == ("image/jpeg", "160x120")

    lossy_webp = (
        b"RIFF"
        + struct.pack("<I", 22)
        + b"WEBP"
        + b"VP8 "
        + struct.pack("<I", 10)
        + b"\x00\x00\x00"
        + b"\x9d\x01\x2a"
        + struct.pack("<HH", 640, 480)
    )
    assert vision.validate_sign_image(lossy_webp, "image/webp") == ("image/webp", "640x480")


def test_gemini_sanitization_model_validation_and_windows_filename(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("TRANSITLENS_ENABLE_GEMINI", "1")
    monkeypatch.setenv("GEMINI_MODEL", "../bad/model?x=1")

    captured_url: list[str] = []

    class FakeNullResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": (
                                        '{"detected_lines": ["M1"], '
                                        '"detected_stations": [], '
                                        '"platform_hint": "null", '
                                        '"direction_hint": "none", '
                                        '"summary": "Board checked."}'
                                    )
                                }
                            ]
                        }
                    }
                ]
            }

    def fake_post(url: str, **kwargs: object) -> FakeNullResponse:
        captured_url.append(url)
        return FakeNullResponse()

    monkeypatch.setattr(httpx, "post", fake_post)
    result = vision.analyze_sign(
        image_bytes=make_png(),
        content_type="image/png",
        filename=r"C:\transit\signs\board.png",
    )
    assert result.filename == "board.png"
    assert result.platform_hint is None
    assert result.direction_hint is None
    assert vision.DEFAULT_GEMINI_MODEL in captured_url[0]
    assert "../" not in captured_url[0]


def test_validation_rejects_bad_mime_magic_empty_and_oversized() -> None:
    with pytest.raises(vision.SignValidationError) as exc_mime:
        vision.validate_sign_image(b"<svg></svg>", "image/svg+xml")
    assert exc_mime.value.status_code == 415

    with pytest.raises(vision.SignValidationError) as exc_magic:
        vision.validate_sign_image(b"not really a png file", "image/png")
    assert exc_magic.value.status_code == 400

    with pytest.raises(vision.SignValidationError) as exc_empty:
        vision.validate_sign_image(b"", "image/png")
    assert exc_empty.value.status_code == 400

    with pytest.raises(vision.SignValidationError) as exc_big:
        vision.validate_sign_image(b"\x89PNG\r\n\x1a\n" + b"0" * vision.MAX_IMAGE_BYTES, "image/png")
    assert exc_big.value.status_code == 413


def test_gemini_disabled_without_explicit_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("TRANSITLENS_ENABLE_GEMINI", "0")

    called = False

    def fail_if_called(*args: object, **kwargs: object) -> None:
        nonlocal called
        called = True
        raise AssertionError("httpx.post must not be called when Gemini opt-in is off")

    monkeypatch.setattr(httpx, "post", fail_if_called)

    result = vision.analyze_sign(
        image_bytes=make_png(),
        content_type="image/png",
        filename="sign.png",
        hint="M1 Shivajinagar",
    )
    assert result.gemini_enabled is False
    assert result.source == "offline_parser"
    assert called is False


def test_gemini_opt_in_success_and_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setenv("TRANSITLENS_ENABLE_GEMINI", "1")

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": (
                                        '{"detected_lines": ["M1"], '
                                        '"detected_stations": ["Swargate"], '
                                        '"platform_hint": "Platform 1", '
                                        '"direction_hint": "PCMC", '
                                        '"summary": "Metro Line 1 board pointing to PCMC."}'
                                    )
                                }
                            ]
                        }
                    }
                ]
            }

    monkeypatch.setattr(httpx, "post", lambda *a, **kw: FakeResponse())
    ok = vision.analyze_sign(image_bytes=make_png(), content_type="image/png", filename="board.png")
    assert ok.gemini_enabled is True
    assert ok.source == "gemini_vision"
    assert "M1" in ok.detected_lines
    assert ok.platform_hint == "Platform 1"
    assert ok.direction_hint == "PCMC"

    def raise_connect(*args: object, **kwargs: object) -> None:
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "post", raise_connect)
    fallback = vision.analyze_sign(
        image_bytes=make_png(),
        content_type="image/png",
        filename="board.png",
        hint="Bus 101 SPPU",
    )
    assert fallback.source == "offline_fallback"
    assert "B101" in fallback.detected_lines
    assert len(fallback.warnings) == 1


def test_direction_extraction_does_not_bleed_across_hint_and_filename(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TRANSITLENS_ENABLE_GEMINI", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    res = vision.analyze_sign(
        image_bytes=make_png(),
        content_type="image/png",
        filename="transit-sign-capture.png",
        hint="M2 Platform 2 towards Ramwadi",
        language="en",
    )
    assert res.direction_hint == "Ramwadi"
    assert "M2" in res.detected_lines
    assert any("Ramwadi" in s for s in res.detected_stations)

    filename_only = vision.analyze_sign(
        image_bytes=make_png(),
        content_type="image/png",
        filename="m2_ramwadi_board.png",
        hint="",
        language="en",
    )
    assert "M2" in filename_only.detected_lines
    assert any("Ramwadi" in s for s in filename_only.detected_stations)
