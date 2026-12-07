import sqlite3
from contextlib import closing

HOLDING = ("pending_payment", "confirmed")


class BookingRepository:
    def __init__(self, db_path):
        self.db_path = db_path
        self._create_table()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_table(self):
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS bookings ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "event_id INTEGER NOT NULL, "
                    "user_id INTEGER NOT NULL, "
                    "ticket_type TEXT NOT NULL, "
                    "price REAL NOT NULL, "
                    "discount TEXT NOT NULL, "
                    "status TEXT NOT NULL)"
                )

    def save(self, booking):
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO bookings (event_id, user_id, ticket_type, price, "
                    "discount, status) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        booking["event_id"],
                        booking["user_id"],
                        booking["ticket_type"],
                        booking["price"],
                        booking["discount"],
                        booking["status"],
                    ),
                )
                return cursor.lastrowid

    def find_by_id(self, booking_id):
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM bookings WHERE id = ?", (booking_id,)
            ).fetchone()
        return dict(row) if row else None

    def update_status(self, booking_id, status):
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id)
                )

    def count_holding(self, event_id):
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM bookings WHERE event_id = ? "
                "AND status IN (?, ?)",
                (event_id,) + HOLDING,
            ).fetchone()
        return row["total"]

    def find_holding_for_user_event(self, user_id, event_id):
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM bookings WHERE user_id = ? AND event_id = ? "
                "AND status IN (?, ?)",
                (user_id, event_id) + HOLDING,
            ).fetchone()
        return dict(row) if row else None

    def list_holding_for_event(self, event_id):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM bookings WHERE event_id = ? AND status IN (?, ?)",
                (event_id,) + HOLDING,
            ).fetchall()
        return [dict(row) for row in rows]

    def list_by_user(self, user_id):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM bookings WHERE user_id = ? ORDER BY id DESC",
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]
