"""Tests use DATABASE_URL if TEST_DATABASE_URL is set, otherwise a small local Postgres (pgserver)."""
import os
import tempfile
from pathlib import Path

import psycopg
import pytest

# Own policy index, so tests never disturb a running app. Set before app.config is imported.
os.environ["CHROMA_DIR"] = tempfile.mkdtemp(prefix="helpdesk-chroma-")

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def database_url(tmp_path_factory):
    url = os.getenv("TEST_DATABASE_URL")
    if url:
        yield url
        return
    pgserver = pytest.importorskip("pgserver")
    server = pgserver.get_server(tmp_path_factory.mktemp("pg"), cleanup_mode="stop")
    admin = server.get_uri()
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute((ROOT / "db" / "init.sql").read_text(encoding="utf-8"))
    yield admin.replace("postgres:@", "helpdesk:helpdesk@")
    server.cleanup()
