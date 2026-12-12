"""SQLite history for directory scans."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,
    scanned_at TEXT NOT NULL,
    depth INTEGER NOT NULL,
    file_count INTEGER NOT NULL,
    total_bytes INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS scan_entries (
    scan_id INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    is_dir INTEGER NOT NULL,
    size INTEGER NOT NULL,
    pruned INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_entries_scan ON scan_entries(scan_id);
"""


def connect(path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def record(conn, result, depth):
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cursor = conn.execute(
        "INSERT INTO scans (root, scanned_at, depth, file_count, total_bytes) VALUES (?, ?, ?, ?, ?)",
        (result.root, stamp, depth, result.file_count, result.total_bytes),
    )
    scan_id = cursor.lastrowid
    rows = []
    for entry in result.entries:
        for node in entry.walk():
            if node.is_dir:
                continue
            rows.append((scan_id, node.name, 0, node.size, int(node.pruned)))
    conn.executemany(
        "INSERT INTO scan_entries (scan_id, name, is_dir, size, pruned) VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    return scan_id


def recent(conn, limit=10):
    return conn.execute(
        "SELECT id, root, scanned_at, file_count, total_bytes FROM scans ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def largest(conn, limit=10):
    return conn.execute(
        "SELECT name, MAX(size) AS size FROM scan_entries GROUP BY name ORDER BY size DESC LIMIT ?",
        (limit,),
    ).fetchall()
