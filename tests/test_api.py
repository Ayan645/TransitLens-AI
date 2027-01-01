"""End-to-end FastAPI endpoint tests using TestClient."""

from __future__ import annotations

import struct
import zlib

from fastapi.testclient import TestClient

from transitlens.app import app

client = TestClient(app)


def _tiny_png() -> bytes:
    def chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x00\x00\x00" * 4 for _ in range(4))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def test_health_and_offline_defaults(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.delenv("TRANSITLENS_ENABLE_GEMINI", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["offline_mode"] is True
    assert body["gemini_enabled"] is False
    assert body["sample_data"] is True
    assert body["supported_languages"] == ["en", "hi", "mr"]


def test_root_html_and_static_assets_have_security_headers() -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "TransitLens-AI" in res.text
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in res.headers["content-security-policy"]
    assert "media-src 'self' blob:" in res.headers["content-security-policy"]
    assert "'unsafe-inline'" not in res.headers["content-security-policy"]

    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_stations_and_alerts_endpoints_localized() -> None:
    stations = client.get("/api/v1/stations?lang=mr")
    assert stations.status_code == 200
    data = stations.json()
    assert data["language"] == "mr"
    assert data["sample_data"] is True
    assert len(data["stations"]) == 17
    assert any("शिवाजीनगर" in s["name"] for s in data["stations"])

    alerts = client.get("/api/v1/alerts?lang=hi")
    assert alerts.status_code == 200
    assert len(alerts.json()["alerts"]) >= 1


def test_plan_endpoint_success_and_error_cases() -> None:
    ok = client.post(
        "/api/v1/plan",
        json={
            "origin": "shivajinagar",
            "destination": "kothrud",
            "preference": "fastest",
            "language": "en",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["total_duration_min"] > 0

    same = client.post("/api/v1/plan", json={"origin": "swargate", "destination": "swargate"})
    assert same.status_code == 200
    assert same.json()["total_duration_min"] == 0

    unknown = client.post("/api/v1/plan", json={"origin": "unknown_stop", "destination": "swargate"})
    assert unknown.status_code == 404

    unreachable = client.post(
        "/api/v1/plan",
        json={
            "origin": "pcmc",
            "destination": "kothrud",
            "avoid_lines": ["M1", "M2", "B101", "B202", "B303", "WALK"],
        },
    )
    assert unreachable.status_code == 404

    bad_pref = client.post(
        "/api/v1/plan",
        json={"origin": "pcmc", "destination": "kothrud", "preference": "teleport"},
    )
    assert bad_pref.status_code == 422


def test_ask_endpoint_multilingual() -> None:
    res = client.post("/api/v1/ask", json={"query": "शिवाजीनगर ते कोथरूड सर्वात जलद मार्ग"})
    assert res.status_code == 200
    body = res.json()
    assert body["detected_language"] == "mr"
    assert body["intent"] == "plan_trip"
    assert body["plan"] is not None


def test_analyze_sign_endpoint_validation_and_offline_fallback() -> None:
    valid = client.post(
        "/api/v1/analyze-sign",
        files={"image": ("m2_sign.png", _tiny_png(), "image/png")},
        data={"hint": "M2 Platform 2 towards Ramwadi", "language": "en"},
    )
    assert valid.status_code == 200
    body = valid.json()
    assert body["source"] == "offline_parser"
    assert body["image_dimensions"] == "4x4"
    assert "M2" in body["detected_lines"]
    assert body["platform_hint"] == "Platform 2"

    hint_only = client.post(
        "/api/v1/analyze-sign",
        data={"hint": "Bus 101 at SPPU", "language": "en"},
    )
    assert hint_only.status_code == 200
    assert "B101" in hint_only.json()["detected_lines"]

    bad_mime = client.post(
        "/api/v1/analyze-sign",
        files={"image": ("note.txt", b"hello world", "text/plain")},
    )
    assert bad_mime.status_code == 415

    spoofed = client.post(
        "/api/v1/analyze-sign",
        files={"image": ("fake.png", b"not png bytes", "image/png")},
    )
    assert spoofed.status_code == 400

    oversized = client.post(
        "/api/v1/analyze-sign",
        files={"image": ("huge.png", b"\x89PNG\r\n\x1a\n" + b"0" * (4 * 1024 * 1024), "image/png")},
    )
    assert oversized.status_code == 413

    empty = client.post("/api/v1/analyze-sign", data={"hint": "   "})
    assert empty.status_code == 400
