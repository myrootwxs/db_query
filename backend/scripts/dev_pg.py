"""Manage a portable, embedded PostgreSQL server for local development.

The server runs from an embedded PostgreSQL distribution (via the ``pgserver``
package), so no system-level PostgreSQL installation is required. Data lives in
``backend/.pgdata`` and the server keeps running after this script exits.

On first ``start`` the script creates a ``sample_db`` database and seeds it with
the e-commerce sample data from ``seed_sample.py`` (users, products, orders).
If the backend API is running, the connection is also registered as
``sample-ecommerce`` (idempotent, so re-running after a port change rebinds it).

Usage::

    uv run python scripts/dev_pg.py start    # start server, create + seed sample_db
    uv run python scripts/dev_pg.py stop     # stop server (data is kept)
    uv run python scripts/dev_pg.py status   # show running state and connection URL
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import sys
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

BACKEND_DIR = Path(__file__).resolve().parent.parent
PGDATA_DIR = BACKEND_DIR / ".pgdata"
SAMPLE_DB = "sample_db"
CONNECTION_NAME = "sample-ecommerce"
API_BASE = "http://localhost:8000"
POSTGRES_PASSWORD = "postgres"  # embedded server uses trust auth; kept for URL convention


def _load_seed_module() -> object:
    """Load seed_sample.py from the backend root (constants and DDL only).

    The module's ``main()`` hardcodes port 5432, so only its module-level
    DDL/DATA constants are reused here.
    """
    spec = importlib.util.spec_from_file_location(
        "seed_sample", BACKEND_DIR / "seed_sample.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load seed_sample.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sample_db_uri(port: int) -> str:
    """Build the sample_db connection URL for the given port."""
    return f"postgresql://postgres:{POSTGRES_PASSWORD}@127.0.0.1:{port}/{SAMPLE_DB}"


async def _ensure_sample_db(admin_uri: str) -> str:
    """Create sample_db if missing and seed it if empty; return its URI."""
    import asyncpg

    seed = _load_seed_module()
    port = urlsplit(admin_uri).port

    admin_conn = await asyncpg.connect(admin_uri)
    try:
        db_exists = await admin_conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1", SAMPLE_DB
        )
        if not db_exists:
            await admin_conn.execute(f'CREATE DATABASE "{SAMPLE_DB}"')
            print(f"Created database {SAMPLE_DB}")
    finally:
        await admin_conn.close()

    sample_uri = _sample_db_uri(port)
    conn = await asyncpg.connect(sample_uri)
    try:
        users_exists = await conn.fetchval(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = 'users'"
        )
        if not users_exists:
            from datetime import datetime

            await conn.execute(seed.DDL)
            await conn.executemany(
                "INSERT INTO users (username, email, age, city) VALUES ($1, $2, $3, $4)",
                seed.USERS,
            )
            await conn.executemany(
                "INSERT INTO products (name, category, price, stock) VALUES ($1, $2, $3, $4)",
                seed.PRODUCTS,
            )
            await conn.executemany(
                "INSERT INTO orders (user_id, product_id, quantity, total_amount, "
                "status, order_date) VALUES ($1, $2, $3, $4, $5, $6)",
                [
                    (uid, pid, qty, amount, status, datetime.fromisoformat(dt))
                    for uid, pid, qty, amount, status, dt in seed.ORDERS
                ],
            )
            print(
                f"Seeded {SAMPLE_DB}: {len(seed.USERS)} users, "
                f"{len(seed.PRODUCTS)} products, {len(seed.ORDERS)} orders"
            )
        else:
            print(f"{SAMPLE_DB} already seeded, skipping")
    finally:
        await conn.close()
    return sample_uri


def _register_connection(sample_uri: str) -> None:
    """Register the sample connection in the running backend API (idempotent)."""
    import httpx

    try:
        response = httpx.put(
            f"{API_BASE}/api/v1/dbs/{CONNECTION_NAME}",
            json={
                "url": sample_uri,
                "description": "Sample e-commerce database (users, products, orders) "
                "managed by scripts/dev_pg.py",
            },
            timeout=5,
        )
        if response.status_code == 200:
            print(f"Registered connection '{CONNECTION_NAME}' in the backend")
        else:
            print(
                f"Backend responded {response.status_code} while registering "
                f"connection: {response.text}"
            )
    except httpx.HTTPError:
        print(
            f"Backend not reachable at {API_BASE}; start it with 'make dev-backend' "
            f"then re-run 'start', or add the connection manually in the UI"
        )


def start() -> None:
    """Start the embedded server, ensure sample_db exists and is seeded."""
    from pgserver import get_server

    server = get_server(PGDATA_DIR, cleanup_mode=None)  # keep running after exit
    admin_uri = server.get_uri()
    print(f"PostgreSQL running (pid {server.get_pid()}, data: {PGDATA_DIR})")

    sample_uri = asyncio.run(_ensure_sample_db(admin_uri))
    print(f"Sample database URL: {sample_uri}")
    _register_connection(sample_uri)


def stop() -> None:
    """Stop the embedded server. Data in .pgdata is kept."""
    from pgserver._commands import pg_ctl
    from pgserver.utils import PostmasterInfo

    info = _read_postmaster_info()
    if info is None or not info.is_running():
        print("PostgreSQL is not running")
        return
    pg_ctl(["-w", "stop"], pgdata=PGDATA_DIR)
    print(f"PostgreSQL stopped (pid {info.pid})")


def _read_postmaster_info() -> Optional[object]:
    """Read postmaster.pid from pgdata, or None if the file is absent."""
    from pgserver.utils import PostmasterInfo

    return PostmasterInfo.read_from_pgdata(PGDATA_DIR)


def status() -> None:
    """Print running state and connection URLs."""
    info = _read_postmaster_info()
    if info is None or not info.is_running():
        print(f"PostgreSQL is not running (data: {PGDATA_DIR})")
        return
    print(f"PostgreSQL running (pid {info.pid}, data: {PGDATA_DIR})")
    print(f"  admin URL:   {info.get_uri()}")
    print(f"  sample URL:  {_sample_db_uri(info.port)}")


def main() -> None:
    """Parse arguments and dispatch to the selected command."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["start", "stop", "status"])
    args = parser.parse_args()

    if args.command == "start":
        start()
    elif args.command == "stop":
        stop()
    else:
        status()


if __name__ == "__main__":
    sys.exit(main())
