import sqlite3
from contextlib import closing


class NotificationRepository:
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
                    "CREATE TABLE IF NOT EXISTS notifications ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "user_id INTEGER NOT NULL, "
                    "message TEXT NOT NULL)"
                )

    def save(self, notification):
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                    (notification["user_id"], notification["message"]),
                )
                return cursor.lastrowid

    def list_for_user(self, user_id):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC",
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]
