import sqlite3
from contextlib import closing

EDITABLE_COLUMNS = (
    "title",
    "category",
    "event_date",
    "venue",
    "seats",
    "price",
    "status",
)


class EventRepository:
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
                    "CREATE TABLE IF NOT EXISTS events ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "title TEXT NOT NULL, "
                    "category TEXT NOT NULL, "
                    "event_date TEXT NOT NULL, "
                    "venue TEXT NOT NULL, "
                    "seats INTEGER NOT NULL, "
                    "price REAL NOT NULL, "
                    "organizer_id INTEGER NOT NULL, "
                    "status TEXT NOT NULL)"
                )

    def save(self, event):
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO events (title, category, event_date, venue, "
                    "seats, price, organizer_id, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        event["title"],
                        event["category"],
                        event["event_date"],
                        event["venue"],
                        event["seats"],
                        event["price"],
                        event["organizer_id"],
                        event["status"],
                    ),
                )
                return cursor.lastrowid

    def find_by_id(self, event_id):
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM events WHERE id = ?", (event_id,)
            ).fetchone()
        return dict(row) if row else None

    def update(self, event_id, fields):
        for column in fields:
            if column not in EDITABLE_COLUMNS:
                raise ValueError("Cannot update column: " + column)
        if not fields:
            return
        assignments = ", ".join(column + " = ?" for column in fields)
        values = list(fields.values()) + [event_id]
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "UPDATE events SET " + assignments + " WHERE id = ?", values
                )

    def search(
        self,
        status=None,
        title=None,
        category=None,
        event_date=None,
        organizer_id=None,
    ):
        conditions = []
        params = []
        if status is not None:
            conditions.append("status = ?")
            params.append(status)
        if title is not None:
            conditions.append("title LIKE ?")
            params.append("%" + title + "%")
        if category is not None:
            conditions.append("category = ?")
            params.append(category)
        if event_date is not None:
            conditions.append("event_date = ?")
            params.append(event_date)
        if organizer_id is not None:
            conditions.append("organizer_id = ?")
            params.append(organizer_id)

        query = "SELECT * FROM events"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY event_date, id"

        with closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
