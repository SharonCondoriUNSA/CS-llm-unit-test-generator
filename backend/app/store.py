import json
import sqlite3
from contextlib import closing
from pathlib import Path


class Store:
    """One atomic snapshot per experiment, committed after each engine event."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, body TEXT NOT NULL)"
            )

    def save(self, record: dict) -> None:
        with closing(sqlite3.connect(self.path, timeout=10)) as conn, conn:
            conn.execute(
                "INSERT INTO experiments VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET body=excluded.body",
                (record["id"], json.dumps(record, ensure_ascii=False)),
            )

    def get(self, key: str) -> dict | None:
        with closing(sqlite3.connect(self.path)) as conn:
            row = conn.execute("SELECT body FROM experiments WHERE id=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def all(self) -> list[dict]:
        with closing(sqlite3.connect(self.path)) as conn:
            return [
                json.loads(row[0])
                for row in conn.execute("SELECT body FROM experiments ORDER BY rowid DESC")
            ]

    def recover(self) -> None:
        for record in self.all():
            if record["status"] in {"pendiente", "en curso"}:
                record.update(
                    status="interrumpido", error="El servicio se reinició durante el experimento."
                )
                self.save(record)
