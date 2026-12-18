"""Persistent usage ledger for metered billing.

Implements a thread‑safe, WAL‑mode SQLite database that stores exact int64 usage
records. No floating‑point columns are used; all quantities are 64‑bit integers.
"""

import sqlite3
import threading
from pathlib import Path
from typing import NamedTuple, Optional

# Define a named tuple for a ledger entry.
class LedgerEntry(NamedTuple):
    event_id: int
    timestamp_us: int
    tenant_id: int
    tier_used: int
    cpu_time_us: int
    peak_rss_bytes: int
    tokens_in: int
    tokens_out: int
    microcredits_charged: int
    status_code: int  # 0 = OK, non‑zero = error


class PersistentUsageLedger:
    """Persistent, crash‑safe usage ledger backed by SQLite WAL mode."""

    _DB_PATH = Path("/var/lib/cn2_nanocore/usage_ledger.db")  # default location

    def __init__(self, db_path: Optional[Path] = None, tenant_id: int = 1):
        self._db_path = db_path or self._DB_PATH
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._ensure_schema()

    # --------------------------------------------------------------------- #
    # Internal: ensure schema exists and WAL mode is set.
    # --------------------------------------------------------------------- #
    def _ensure_schema(self) -> None:
        conn = sqlite3.connect(str(self._db_path))
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS usage_events (
                    event_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_us      INTEGER NOT NULL,
                    tenant_id         INTEGER NOT NULL,
                    tier_used         INTEGER NOT NULL,
                    cpu_time_us       INTEGER NOT NULL,
                    peak_rss_bytes    INTEGER NOT NULL,
                    tokens_in         INTEGER NOT NULL,
                    tokens_out        INTEGER NOT NULL,
                    microcredits_charged INTEGER NOT NULL,
                    status_code       INTEGER NOT NULL
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    # --------------------------------------------------------------------- #
    # Public: record a usage event atomically.
    # --------------------------------------------------------------------- #
    def record_event(
        self,
        timestamp_us: int,
        tenant_id: int,
        tier_used: int,
        cpu_time_us: int,
        peak_rss_bytes: int,
        tokens_in: int,
        tokens_out: int,
        microcredits_charged: int,
        status_code: int = 0,
    ) -> int:
        """Insert a usage event and return the generated event_id."""
        with self._lock:
            conn = sqlite3.connect(str(self._db_path))
            try:
                conn.execute(
                    """
                    INSERT INTO usage_events
                    (timestamp_us, tenant_id, tier_used, cpu_time_us,
                     peak_rss_bytes, tokens_in, tokens_out,
                     microcredits_charged, status_code)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        timestamp_us,
                        tenant_id,
                        tier_used,
                        cpu_time_us,
                        peak_rss_bytes,
                        tokens_in,
                        tokens_out,
                        microcredits_charged,
                        status_code,
                    ),
                )
                conn.commit()
                event_id = conn.execute("SELECT last_insert_rowid();").fetchone()[0]
            finally:
                conn.close()
            return event_id

    # --------------------------------------------------------------------- #
    # Public: export all usage for a tenant as JSON.
    # --------------------------------------------------------------------- #
    def export_billing_json(self, tenant_id: int) -> str:
        """Return a JSON string with all usage events for the given tenant."""
        import json

        with self._lock:
            conn = sqlite3.connect(str(self._db_path))
            try:
                conn.row_factory = sqlite3.Row
                cur = conn.execute(
                    "SELECT timestamp_us, cpu_time_us, peak_rss_bytes, "
                    "tokens_in, tokens_out, microcredits_charged, status_code "
                    "FROM usage_events WHERE tenant_id = ? ORDER BY timestamp_us;",
                    (tenant_id,),
                )
                rows = conn.fetchall()
            finally:
                conn.close()

        # Build list of dicts
        data = []
        for row in conn.execute(
            "SELECT timestamp_us, cpu_time_us, peak_rss_bytes, "
            "tokens_in, tokens_out, microcredits_charged, status_code "
            "FROM usage_events WHERE tenant_id = ? ORDER BY timestamp_us;",
            (tenant_id,),
        ):
            data.append({
                "timestamp_us": row["timestamp_us"],
                "cpu_time_us": row["cpu_time_us"],
                "peak_rss_bytes": row["peak_rss_bytes"],
                "tokens_in": row["tokens_in"],
                "tokens_out": row["tokens_out"],
                "microcredits_charged": row["microcredits_charged"],
                "status_code": row["status_code"],
            })
        return json.dumps(data, separators=(",", ":"))
        return json.dumps(data, separators=(",", ":"))

    # --------------------------------------------------------------------- #
    # Utility: get count of events for a tenant (optional helper)
    # --------------------------------------------------------------------- #
    def count_events(self, tenant_id: int) -> int:
        with self._lock:
            conn = sqlite3.connect(str(self._db_path))
            try:
                cur = conn.execute(
                    "SELECT COUNT(*) FROM usage_events WHERE tenant_id = ?;", (tenant_id,)
                )
                return cur.fetchone()[0]
            finally:
                conn.close()