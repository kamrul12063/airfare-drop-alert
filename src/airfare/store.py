"""SQLite storage for tickets and price history."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

from .models import Ticket

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
  id INTEGER PRIMARY KEY, owner TEXT, origin TEXT, destination TEXT, departure TEXT,
  carrier TEXT, flight_numbers TEXT, cabin TEXT, paid_price REAL, currency TEXT, change_fee REAL
);
CREATE TABLE IF NOT EXISTS price_history (
  ticket_id INTEGER, checked_at TEXT, price REAL, alerted INTEGER
);
"""


class Store:
    def __init__(self, path: str | Path = "airfare.db"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def add(self, t: Ticket) -> int:
        cur = self.db.execute(
            "INSERT INTO tickets VALUES (NULL,?,?,?,?,?,?,?,?,?,?)",
            (t.owner, t.origin, t.destination, t.departure.isoformat(), t.carrier,
             ",".join(t.flight_numbers), t.cabin, t.paid_price, t.currency, t.change_fee),
        )
        self.db.commit()
        return cur.lastrowid

    def tickets(self) -> list[Ticket]:
        rows = self.db.execute("SELECT * FROM tickets WHERE departure >= ?", (date.today().isoformat(),))
        return [Ticket(r[1], r[2], r[3], date.fromisoformat(r[4]), r[5], tuple(r[6].split(",")),
                       r[7], r[8], r[9], r[10], id=r[0]) for r in rows]

    def log(self, ticket_id: int, price: float | None, alerted: bool) -> None:
        self.db.execute("INSERT INTO price_history VALUES (?,?,?,?)",
                        (ticket_id, datetime.now().isoformat(timespec="seconds"), price, int(alerted)))
        self.db.commit()

    def history(self, ticket_id: int) -> list[tuple[str, float]]:
        return self.db.execute("SELECT checked_at, price FROM price_history WHERE ticket_id=? ORDER BY checked_at",
                               (ticket_id,)).fetchall()

    def already_alerted_at(self, ticket_id: int, price: float) -> bool:
        """Avoid spamming: alert again only when the price drops further."""
        row = self.db.execute("SELECT MIN(price) FROM price_history WHERE ticket_id=? AND alerted=1",
                              (ticket_id,)).fetchone()
        return row[0] is not None and price >= row[0]
