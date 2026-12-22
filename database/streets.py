import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "streets.db"


def search_streets(query):

    if not query.strip():
        return []

    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT street_name
            FROM street_names
            WHERE street_name LIKE ?
            ORDER BY street_name
            LIMIT 5
            """,
            (f"%{query}%",)
        )

        rows = cursor.fetchall()

        return [row[0] for row in rows]

    finally:
        conn.close()