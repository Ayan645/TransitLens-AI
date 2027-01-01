# TransitLens-AI

Offline-first multimodal urban mobility assistant MVP built with FastAPI, Pydantic v2, multi-criteria Dijkstra routing, English/Hindi/Marathi (`en`/`hi`/`mr`) localization, and a zero-CDN responsive SVG web interface.

> **Illustrative sample data notice:** All stations, lines, travel times, headways, fares, CO2 estimates, and service disruptions in this repository are *illustrative sample data* modeled after Pune (Metro Lines 1 & 2, PMPML corridors, and walking transfers) for offline demonstration only. They are **not** live MahaMetro or PMPML schedules or official fares.

## Architecture

```mermaid
flowchart LR
    UI["Offline Single-Page UI\n(HTML / CSS / JS + Interactive SVG Map)"]
    API["FastAPI App (src/transitlens/app.py)\nSecurity Headers & Validation"]
    NET["network.py\nMulti-criteria Dijkstra Router\n(Illustrative Pune or GTFS-lite)"]
    GTFS["gtfs.py\nGTFS-lite ZIP Importer\n(Bounded CSV + Haversine)"]
    DB["storage.py\nSQLite WAL Store\n(Delay & Trip History)"]
    AST["assistant.py\nEN / HI / MR Intent & Station Parser"]
    VIS["vision.py\nOffline Sign Analyzer\n(Magic-Byte + Size Validation)"]
    I18N["multilingual.py\nEN / HI / MR Templates"]
    GEM["Optional Google Gemini Vision\n(Disabled unless opt-in flag + key)"]

    UI --> API
    API --> NET
    API --> GTFS
    API --> DB
    GTFS --> NET
    API --> AST
    API --> VIS
    AST --> NET
    NET --> I18N
    AST --> I18N
    VIS --> NET
    VIS -. "TRANSITLENS_ENABLE_GEMINI=1\n+ GEMINI_API_KEY" .-> GEM
```

## Key Features

- **Zero paid API calls by default:** Runs 100% offline with deterministic sample data and zero external CDN assets.
- **Multi-criteria Dijkstra routing:** Optimizes over the expanded `(station, current_line, has_boarded)` state graph for:
  - `fastest` (total ride + transfer wait + simulated delay time)
  - `fewest_transfers` (number of line changes, then time)
  - `lowest_fare` (INR fare with per-boarding base fare + segment fare)
- **Line avoidance & disruption overlays:** Toggle simulated delays on/off or avoid specific lines (`M1`, `M2`, `101`, `202`, `303`).
- **Multilingual support (`en`, `hi`, `mr`):** Localized station names, route summaries, step-by-step directions, alerts, assistant prompts, `aria-label`s, and UI labels in English, Hindi, and Marathi.
- **Turn-by-turn accessibility & offline voice guidance:** Skip-to-main-content link, ARIA radiogroup keyboard navigation, polite screen-reader route/step announcer (`#sr-announcer`), step-by-step stepper controls (`Prev step` / `Next step`), and browser Web Speech API synthesis (`en-IN` / `hi-IN` / `mr-IN`) with per-step playback and graceful fallback when `speechSynthesis` is unavailable.
- **Natural-language assistant (`POST /api/v1/ask`):** Handles EN/HI/MR route queries, station aliases (`SPPU`, `Vanaz`, `Viman Nagar`), reversed word order (`to X from Y`), alert queries, and station listings.
- **Safe sign/timetable analyzer (`POST /api/v1/analyze-sign`):** Supports file uploads and inline browser rear-camera capture (`getUserMedia` + canvas JPEG snapshot with mobile `capture="environment"` fallback). Strictly validates MIME type (`image/png`, `image/jpeg`, `image/webp`), file magic bytes, and size (max 4 MB). Extracts dimensions, line codes, stations, platform, and direction hints offline; optionally invokes Google Gemini Vision when explicitly opted in, with timeout and graceful fallback.
- **Interactive offline SVG map:** Highlights active paths, dims non-active edges, marks disrupted corridors with dashed strokes, supports keyboard/mouse station selection, and displays origin/destination badges (`A`/`B`).
- **GTFS-lite ZIP importer (`POST /api/v1/gtfs/import` & `POST /api/v1/gtfs/reset`):** Parses standard `stops.txt`, `routes.txt`, `trips.txt`, and `stop_times.txt` feeds with ZIP-bomb/row limits, Haversine distance calculation, post-midnight (`>= 24:00:00`) schedule support, and automatic SVG canvas projection.
- **SQLite delay & trip history persistence (`POST/GET /api/v1/delays`, `GET/DELETE /api/v1/history`):** Thread-safe SQLite WAL store (`TRANSITLENS_DB_PATH`) tracking line delay events, per-line average/peak delay summaries, and recent trip plans.

## Quickstart

### Local Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn transitlens.app:app --reload
```

Open `http://127.0.0.1:8000` in your browser. Interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs`.

### Docker

```bash
docker build -t transitlens-ai .
docker run --rm -p 8000:8000 transitlens-ai
```

### Optional Gemini Vision Configuration

Gemini Vision is **off by default** and makes zero external calls unless **both** environment variables are set (see [.env.example](.env.example)):

```bash
export TRANSITLENS_ENABLE_GEMINI=1
export GEMINI_API_KEY="your-api-key"
export GEMINI_MODEL="gemini-2.0-flash"  # optional
export GEMINI_TIMEOUT_SECONDS=8         # optional
```

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Service status, version, offline/Gemini flag, supported languages |
| `GET` | `/` | Offline single-page web UI with interactive SVG map |
| `GET` | `/api/v1/stations?lang=en&include_disruptions=true` | Localized stations, lines, and map edges |
| `GET` | `/api/v1/alerts?lang=en` | Active simulated disruption alerts |
| `POST` | `/api/v1/plan` | Multi-criteria Dijkstra trip plan (`origin`, `destination`, `preference`, `language`, `avoid_lines`, `include_disruptions`), persisted to SQLite history |
| `POST` | `/api/v1/ask` | Natural-language EN/HI/MR query parsing and itinerary delegation |
| `POST` | `/api/v1/analyze-sign` | Multipart image upload and/or text hint analysis with strict validation |
| `POST` | `/api/v1/delays` | Record an observed or simulated line delay event into SQLite |
| `GET` | `/api/v1/delays` | Query persisted delay events and per-line average/max delay summaries |
| `GET` | `/api/v1/history` | List recent persisted trip plans |
| `DELETE` | `/api/v1/history` | Clear persisted trip history |
| `POST` | `/api/v1/gtfs/import` | Validate and optionally activate a GTFS-lite `.zip` feed (`stops.txt`, `routes.txt`, `trips.txt`, `stop_times.txt`) |
| `POST` | `/api/v1/gtfs/reset` | Restore the default illustrative sample Pune transit network |

### Direction of travel in GTFS-lite feeds

The importer follows each trip’s `stop_sequence`. If a feed only lists A → B, the planner cannot use that segment to go from B to A. A return trip needs a matching service or another path. The built-in Pune sample still uses two-way corridors.

- The import response counts distinct **directed** segments per line in `edge_count`. Repeated trips keep the fastest observed time in each direction independently.
- `GET /api/v1/stations` returns one map edge per line and stop pair. `duration_min` is the time from `source` to `target`. `reverse_duration_min` gives the return time, or `null` for a one-way segment marked with an arrow.
- These times estimate travel on the network. The planner does not check service calendars or whether departures connect at a particular time.

## Testing

```bash
pytest -v
node --check src/transitlens/static/app.js
node --test tests/test_frontend_ui.mjs
```

The test suite covers Dijkstra objective correctness and invariants, disruption overlays, line avoidance, unknown/same-station/unreachable edge cases, EN/HI/MR localization, natural-language intent parsing, sign upload MIME/magic-byte/size validation, disabled-by-default Gemini gating, Gemini fallback handling, GTFS-lite import/projection, SQLite delay/trip persistence, FastAPI endpoint/UI accessibility & live `uvicorn` `/health` smoke checks, and GitHub Actions CI (including a `docker build` + `/health` container smoke job).

## Project Structure

```text
src/transitlens/
  app.py           # FastAPI endpoints, security headers, static serving
  models.py        # Pydantic v2 schemas
  network.py       # Illustrative Pune transit graph, active network registry & Dijkstra
  gtfs.py          # Bounded GTFS-lite ZIP feed parser & coordinate projector
  storage.py       # Thread-safe SQLite WAL store for delays & trip history
  multilingual.py  # EN / HI / MR localization dictionary
  assistant.py     # Natural-language query parser (EN / HI / MR)
  vision.py        # Offline-first sign validator/parser + optional Gemini adapter
  static/          # Zero-CDN HTML/CSS/JS frontend with SVG map
tests/
  conftest.py
  test_accessibility.py
  test_api.py
  test_assistant.py
  test_frontend_ui.mjs
  test_gtfs.py
  test_network.py
  test_storage.py
  test_vision.py
```

## Roadmap

- Live GTFS-RT protobuf polling adapter built on top of the `gtfs.py` and `storage.py` foundation.
- Browser camera capture for live transit sign scanning.
- Optional on-device OCR backend (Tesseract/ONNX) as a zero-cost step between hint parsing and cloud vision.
- Departure-time scheduling (`leave_at` / `arrive_by`) with headway-aware timetables.
