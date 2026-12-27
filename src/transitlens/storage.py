"""SQLite persistence for real-time delay history and recent trip plans."""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from transitlens.models import (
    DelayEventCreate,
    DelayEventRecord,
    LineDelaySummary,
    TripHistoryRecord,
    TripPlanResponse,
)

DEFAULT_DB_PATH = "data/transitlens.db"

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS delay_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    line_id TEXT NOT NULL,
    source_station TEXT,
    target_station TEXT,
    delay_min INTEGER NOT NULL,
    severity TEXT NOT NULL,
    reason TEXT NOT NULL,
    source TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_delay_events_line_time
    ON delay_events (line_id, recorded_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS trip_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    origin_id TEXT NOT NULL,
    origin_name TEXT NOT NULL,
    destination_id TEXT NOT NULL,
    destination_name TEXT NOT NULL,
    preference TEXT NOT NULL,
    language TEXT NOT NULL,
    total_duration_min INTEGER NOT NULL,
    total_fare_inr INTEGER NOT NULL,
    transfers INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trip_history_created
    ON trip_history (created_at DESC, id DESC);
"""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TransitStore:
    """Thread-safe SQLite store for delay reports and planned trip history."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._lock = threading.RLock()
        self._memory_conn: sqlite3.Connection | None = None
        self._initialized = False

    def _connect(self) -> tuple[sqlite3.Connection, bool]:
        if self.db_path == ":memory:":
            if self._memory_conn is None:
                self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
                self._memory_conn.row_factory = sqlite3.Row
            return self._memory_conn, False

        path = Path(self.db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), timeout=5.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn, True

    def _ensure_schema(self) -> None:
        with self._lock:
            if self._initialized and self.db_path == ":memory:":
                return
            conn, should_close = self._connect()
            try:
                conn.executescript(_SCHEMA_SQL)
                conn.commit()
                self._initialized = True
            finally:
                if should_close:
                    conn.close()

    def close(self) -> None:
        """Close any held in-memory SQLite connection."""
        with self._lock:
            if self._memory_conn is not None:
                self._memory_conn.close()
                self._memory_conn = None
            self._initialized = False

    def record_delay(self, event: DelayEventCreate, *, line_id: str | None = None) -> DelayEventRecord:
        """Insert a delay event and return the persisted record."""
        self._ensure_schema()
        canonical_line = line_id or event.line_id
        recorded_at = _utc_now_iso()
        with self._lock:
            conn, should_close = self._connect()
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO delay_events (
                        line_id, source_station, target_station,
                        delay_min, severity, reason, source, recorded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        canonical_line,
                        event.source_station,
                        event.target_station,
                        event.delay_min,
                        event.severity,
                        event.reason.strip(),
                        event.source,
                        recorded_at,
                    ),
                )
                conn.commit()
                row_id = int(cursor.lastrowid or 0)
            finally:
                if should_close:
                    conn.close()

        return DelayEventRecord(
            id=row_id,
            line_id=canonical_line,
            source_station=event.source_station,
            target_station=event.target_station,
            delay_min=event.delay_min,
            severity=event.severity,
            reason=event.reason.strip(),
            source=event.source,
            recorded_at=recorded_at,
        )

    def list_delays(self, *, line_id: str | None = None, limit: int = 50) -> list[DelayEventRecord]:
        """Return recent delay events ordered newest-first."""
        self._ensure_schema()
        bounded_limit = max(1, min(limit, 200))
        with self._lock:
            conn, should_close = self._connect()
            try:
                if line_id:
                    rows = conn.execute(
                        """
                        SELECT id, line_id, source_station, target_station,
                               delay_min, severity, reason, source, recorded_at
                        FROM delay_events
                        WHERE UPPER(line_id) = UPPER(?)
                        ORDER BY id DESC
                        LIMIT ?
                        """,
                        (line_id, bounded_limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT id, line_id, source_station, target_station,
                               delay_min, severity, reason, source, recorded_at
                        FROM delay_events
                        ORDER BY id DESC
                        LIMIT ?
                        """,
                        (bounded_limit,),
                    ).fetchall()
            finally:
                if should_close:
                    conn.close()

        return [
            DelayEventRecord(
                id=int(row["id"]),
                line_id=row["line_id"],
                source_station=row["source_station"],
                target_station=row["target_station"],
                delay_min=int(row["delay_min"]),
                severity=row["severity"],
                reason=row["reason"],
                source=row["source"],
                recorded_at=row["recorded_at"],
            )
            for row in rows
        ]

    def summarize_delays(self, *, line_id: str | None = None) -> list[LineDelaySummary]:
        """Compute per-line delay counts, averages, and peaks via SQL aggregation."""
        self._ensure_schema()
        with self._lock:
            conn, should_close = self._connect()
            try:
                if line_id:
                    rows = conn.execute(
                        """
                        SELECT line_id,
                               COUNT(*) AS event_count,
                               ROUND(AVG(delay_min), 1) AS avg_delay_min,
                               MAX(delay_min) AS max_delay_min,
                               MAX(recorded_at) AS latest_recorded_at
                        FROM delay_events
                        WHERE UPPER(line_id) = UPPER(?)
                        GROUP BY line_id
                        ORDER BY event_count DESC, line_id ASC
                        """,
                        (line_id,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT line_id,
                               COUNT(*) AS event_count,
                               ROUND(AVG(delay_min), 1) AS avg_delay_min,
                               MAX(delay_min) AS max_delay_min,
                               MAX(recorded_at) AS latest_recorded_at
                        FROM delay_events
                        GROUP BY line_id
                        ORDER BY event_count DESC, line_id ASC
                        """
                    ).fetchall()
            finally:
                if should_close:
                    conn.close()

        return [
            LineDelaySummary(
                line_id=row["line_id"],
                event_count=int(row["event_count"]),
                avg_delay_min=float(row["avg_delay_min"]),
                max_delay_min=int(row["max_delay_min"]),
                latest_recorded_at=row["latest_recorded_at"],
            )
            for row in rows
        ]

    def record_trip(self, plan: TripPlanResponse) -> TripHistoryRecord:
        """Persist a completed trip itinerary."""
        self._ensure_schema()
        created_at = _utc_now_iso()
        with self._lock:
            conn, should_close = self._connect()
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO trip_history (
                        origin_id, origin_name, destination_id, destination_name,
                        preference, language, total_duration_min, total_fare_inr,
                        transfers, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        plan.origin.id,
                        plan.origin.name,
                        plan.destination.id,
                        plan.destination.name,
                        plan.preference,
                        plan.language,
                        plan.total_duration_min,
                        plan.total_fare_inr,
                        plan.transfers,
                        created_at,
                    ),
                )
                conn.commit()
                row_id = int(cursor.lastrowid or 0)
            finally:
                if should_close:
                    conn.close()

        return TripHistoryRecord(
            id=row_id,
            origin_id=plan.origin.id,
            origin_name=plan.origin.name,
            destination_id=plan.destination.id,
            destination_name=plan.destination.name,
            preference=plan.preference,
            language=plan.language,
            total_duration_min=plan.total_duration_min,
            total_fare_inr=plan.total_fare_inr,
            transfers=plan.transfers,
            created_at=created_at,
        )

    def list_trips(self, *, limit: int = 20) -> tuple[list[TripHistoryRecord], int]:
        """Return recent trip plans and total persisted trip count."""
        self._ensure_schema()
        bounded_limit = max(1, min(limit, 100))
        with self._lock:
            conn, should_close = self._connect()
            try:
                total_row = conn.execute("SELECT COUNT(*) AS cnt FROM trip_history").fetchone()
                total_count = int(total_row["cnt"]) if total_row else 0
                rows = conn.execute(
                    """
                    SELECT id, origin_id, origin_name, destination_id, destination_name,
                           preference, language, total_duration_min, total_fare_inr,
                           transfers, created_at
                    FROM trip_history
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (bounded_limit,),
                ).fetchall()
            finally:
                if should_close:
                    conn.close()

        trips = [
            TripHistoryRecord(
                id=int(row["id"]),
                origin_id=row["origin_id"],
                origin_name=row["origin_name"],
                destination_id=row["destination_id"],
                destination_name=row["destination_name"],
                preference=row["preference"],
                language=row["language"],
                total_duration_min=int(row["total_duration_min"]),
                total_fare_inr=int(row["total_fare_inr"]),
                transfers=int(row["transfers"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]
        return trips, total_count

    def clear_history(self) -> int:
        """Delete all stored trip history rows and return deleted count."""
        self._ensure_schema()
        with self._lock:
            conn, should_close = self._connect()
            try:
                cursor = conn.execute("DELETE FROM trip_history")
                conn.commit()
                return int(cursor.rowcount or 0)
            finally:
                if should_close:
                    conn.close()


_STORE_LOCK = threading.RLock()
_CACHED_STORE: TransitStore | None = None
_CACHED_PATH: str | None = None


def get_store() -> TransitStore:
    """Return the `TransitStore` configured by `TRANSITLENS_DB_PATH`."""
    global _CACHED_STORE, _CACHED_PATH
    configured = os.getenv("TRANSITLENS_DB_PATH", DEFAULT_DB_PATH).strip() or DEFAULT_DB_PATH
    with _STORE_LOCK:
        if _CACHED_STORE is None or _CACHED_PATH != configured:
            if _CACHED_STORE is not None:
                _CACHED_STORE.close()
            _CACHED_STORE = TransitStore(configured)
            _CACHED_PATH = configured
        return _CACHED_STORE
