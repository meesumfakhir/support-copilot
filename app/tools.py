import sqlite3
from pathlib import Path

SEED = (Path(__file__).parents[1] / "data" / "seed.sql").read_text()

def get_ticket(ticket_id: int):
    db = sqlite3.connect(":memory:")
    db.executescript(SEED)
    db.execute("PRAGMA query_only = ON")
    return db.execute("SELECT id, status, subject FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
