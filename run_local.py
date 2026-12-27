"""Run without Docker, using a small Postgres stored in ./pgdata.

    pip install -r requirements-dev.txt
    python run_local.py          # web app on http://localhost:8090
    python run_local.py eval     # the 10 test questions
"""
import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

import pgserver
import psycopg

ROOT = Path(__file__).resolve().parent


def start_database():
    # After a forced close, Postgres can need about 30 seconds to recover, so keep trying.
    for attempt in range(12):
        try:
            server = pgserver.get_server(ROOT / "pgdata", cleanup_mode="stop")
            admin = server.get_uri()
            psycopg.connect(admin, connect_timeout=5).close()
            break
        except (AssertionError, subprocess.SubprocessError, psycopg.OperationalError):
            if attempt == 11:
                raise
            pgserver.PostgresServer._instances.clear()  # or it returns the same failed object
            print("Waiting for the database to recover...", flush=True)
            time.sleep(5)
    with psycopg.connect(admin, autocommit=True) as conn:
        if not conn.execute("SELECT to_regclass('public.employees')").fetchone()[0]:
            conn.execute((ROOT / "db" / "init.sql").read_text(encoding="utf-8"))
    os.environ["DATABASE_URL"] = admin.replace("postgres:@", "helpdesk:helpdesk@")
    return server


if __name__ == "__main__":
    server = start_database()  # before importing the app, which reads DATABASE_URL
    if sys.argv[1:] == ["eval"]:
        from tests.run_eval import main
        sys.stdout.reconfigure(encoding="utf-8")
        sys.exit(not asyncio.run(main()))
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.getenv("PORT", "8090")))
