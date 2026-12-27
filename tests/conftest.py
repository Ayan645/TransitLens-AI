"""Pytest fixtures ensuring isolated SQLite storage and clean network state."""

from __future__ import annotations

import pytest

from transitlens.network import reset_active_network
from transitlens.storage import get_store


@pytest.fixture(autouse=True)
def _isolated_runtime(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path_factory.mktemp("transitlens_db") / "test.db"
    monkeypatch.setenv("TRANSITLENS_DB_PATH", str(db_file))
    reset_active_network()
    yield
    reset_active_network()
    get_store().close()
