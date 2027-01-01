"""Accessibility, localization parity, and live server health smoke tests."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from fastapi.testclient import TestClient

from transitlens.app import app
from transitlens.multilingual import MODE_LABELS, PREFERENCE_LABELS, STRINGS

client = TestClient(app)


def test_root_html_accessibility_landmarks_and_csp_hygiene() -> None:
    res = client.get("/")
    assert res.status_code == 200
    html = res.text

    assert 'class="skip-link" href="#main-content"' in html
    assert '<main id="main-content"' in html
    assert 'id="sr-announcer"' in html
    assert 'aria-live="polite"' in html
    assert 'role="radiogroup" aria-labelledby="pref-legend"' in html
    assert 'role="radio"' in html
    assert 'aria-checked="true"' in html
    assert 'id="guidance-toolbar"' in html
    assert 'id="tts-toggle-btn"' in html
    assert 'id="step-prev-btn"' in html
    assert 'id="step-next-btn"' in html
    assert 'id="sign-file"' in html and 'capture="environment"' in html
    assert 'id="camera-open-btn"' in html
    assert 'id="camera-capture-btn"' in html
    assert 'id="camera-stop-btn"' in html
    assert 'id="camera-video"' in html
    assert 'id="sign-clear-btn"' in html
    assert client.get("/static/app.js").status_code == 200
    css_res = client.get("/static/styles.css")
    assert css_res.status_code == 200
    assert "[hidden]" in css_res.text and "display: none" in css_res.text
    # Strict CSP compatibility: no inline style attributes or inline JS handlers.
    assert " style=" not in html
    assert "onclick=" not in html.lower()


def test_multilingual_python_tables_have_full_en_hi_mr_parity() -> None:
    base_keys = set(STRINGS["en"].keys())
    assert set(STRINGS["hi"].keys()) == base_keys
    assert set(STRINGS["mr"].keys()) == base_keys
    assert set(PREFERENCE_LABELS["en"].keys()) == set(PREFERENCE_LABELS["hi"].keys()) == set(PREFERENCE_LABELS["mr"].keys())
    assert set(MODE_LABELS["en"].keys()) == set(MODE_LABELS["hi"].keys()) == set(MODE_LABELS["mr"].keys())


def test_uvicorn_live_health_and_root_smoke() -> None:
    """Exercise the same /health check used by Dockerfile HEALTHCHECK against live uvicorn."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    repo_root = Path(__file__).resolve().parents[1]
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "transitlens.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(repo_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={"PATH": "", "PYTHONPATH": str(repo_root / "src"), "TRANSITLENS_ENABLE_GEMINI": "0"},
    )
    try:
        health_url = f"http://127.0.0.1:{port}/health"
        last_err: Exception | None = None
        for _ in range(40):
            if proc.poll() is not None:
                stderr_out = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
                raise AssertionError(f"uvicorn exited early ({proc.returncode}): {stderr_out}")
            try:
                with urllib.request.urlopen(health_url, timeout=1.5) as resp:
                    assert resp.status == 200
                    payload = json.loads(resp.read().decode("utf-8"))
                    assert payload["status"] == "ok"
                    assert payload["offline_mode"] is True
                    assert payload["gemini_enabled"] is False
                    break
            except Exception as exc:  # pragma: no cover - startup polling
                last_err = exc
                time.sleep(0.15)
        else:
            raise AssertionError(f"Live uvicorn health check timed out: {last_err}")

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1.5) as root_resp:
            assert root_resp.status == 200
            assert "TransitLens-AI" in root_resp.read().decode("utf-8")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
