import sqlite3
from contextlib import closing


class PaymentRepository:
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
                    "CREATE TABLE IF NOT EXISTS payments ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "booking_id INTEGER NOT NULL, "
                    "amount REAL NOT NULL, "
                    "status TEXT NOT NULL, "
                    "reference TEXT NOT NULL)"
                )

    def save(self, payment):
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO payments (booking_id, amount, status, reference) "
                    "VALUES (?, ?, ?, ?)",
                    (
                        payment["booking_id"],
                        payment["amount"],
                        payment["status"],
                        payment["reference"],
                    ),
                )
                return cursor.lastrowid

    def find_by_booking(self, booking_id):
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM payments WHERE booking_id = ? ORDER BY id DESC",
                (booking_id,),
            ).fetchone()
        return dict(row) if row else None

    def update_status(self, payment_id, status):
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "UPDATE payments SET status = ? WHERE id = ?", (status, payment_id)
                )
