import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).parent / "bca_bot.db"

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference TEXT,
                date TEXT,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                classification TEXT NOT NULL,
                discovered_at TEXT NOT NULL,
                delivery_status TEXT NOT NULL DEFAULT 'pending'
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS notification_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                notification_id INTEGER NOT NULL,
                destination_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                telegram_message_id INTEGER,
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                delivered_at TEXT,

                UNIQUE(notification_id, destination_id),

                FOREIGN KEY (notification_id)
                    REFERENCES notifications(id)
            )
        """)

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(notifications)"
            ).fetchall()
        }

        if "exam_type" not in columns:
            connection.execute("""
                ALTER TABLE notifications
                ADD COLUMN exam_type TEXT NOT NULL DEFAULT 'unknown'
            """)

        if "course_duration" not in columns:
            connection.execute("""
                ALTER TABLE notifications
                ADD COLUMN course_duration TEXT NOT NULL DEFAULT 'unknown'
            """)


def save_notification(notification, result, delivery_status="pending"):
    from datetime import datetime, timezone

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT OR IGNORE INTO notifications (
                reference,
                date,
                title,
                url,
                classification,
                discovered_at,
                delivery_status,
                exam_type,
                course_duration
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            notification.get("reference"),
            notification.get("date"),
            notification["title"],
            notification["url"],
            result["classification"],
            datetime.now(timezone.utc).isoformat(),
            delivery_status,
            result["exam_type"],
            result["course_duration"]
        ))

        return cursor.rowcount == 1

def notification_exists(url):
    with get_connection() as connection:
        result = connection.execute("""
            SELECT 1
            FROM notifications
            WHERE url = ?
            LIMIT 1
        """, (url,)).fetchone()

        return result is not None

def get_pending_notifications():
    with get_connection() as connection:
        return connection.execute("""
            SELECT *
            FROM notifications
            WHERE delivery_status = 'pending'
            ORDER BY discovered_at ASC
        """).fetchall()

def prepare_deliveries(notification_id, destinations):
    with get_connection() as connection:
        for destination_id in destinations:
            connection.execute("""
                INSERT OR IGNORE INTO notification_deliveries (
                    notification_id,
                    destination_id
                )
                VALUES (?, ?)
            """, (notification_id, destination_id))

def get_pending_deliveries():
    with get_connection() as connection:
        return connection.execute("""
            SELECT
                d.id AS delivery_id,
                d.notification_id,
                d.destination_id,
                d.attempts,
                n.reference,
                n.date,
                n.title,
                n.url,
                n.exam_type,
                n.course_duration
            FROM notification_deliveries AS d
            JOIN notifications AS n
                ON n.id = d.notification_id
            WHERE d.status = 'pending'
            ORDER BY n.discovered_at ASC, d.id ASC
        """).fetchall()

def record_delivery_attempt(delivery_id):
    with get_connection() as connection:
        connection.execute("""
            UPDATE notification_deliveries
            SET attempts = attempts + 1
            WHERE id = ?
        """, (delivery_id,))


def mark_delivery_delivered(delivery_id, message_id):
    from datetime import datetime, timezone

    with get_connection() as connection:
        connection.execute("""
            UPDATE notification_deliveries
            SET
                status = 'delivered',
                telegram_message_id = ?,
                delivered_at = ?,
                last_error = NULL
            WHERE id = ?
        """, (
            message_id,
            datetime.now(timezone.utc).isoformat(),
            delivery_id
        ))

        connection.execute("""
            UPDATE notifications
            SET delivery_status = 'delivered'
            WHERE id = (
                SELECT notification_id
                FROM notification_deliveries
                WHERE id = ?
            )
            AND NOT EXISTS (
                SELECT 1
                FROM notification_deliveries
                WHERE notification_id = notifications.id
                AND status != 'delivered'
            )
        """, (delivery_id,))


def mark_delivery_failed(delivery_id, error):
    with get_connection() as connection:
        connection.execute("""
            UPDATE notification_deliveries
            SET last_error = ?
            WHERE id = ?
        """, (str(error)[:1000], delivery_id))

def mark_as_delivered(notification_id):
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE notifications
            SET delivery_status = 'delivered'
            WHERE id = ?
        """, (notification_id,))

        return cursor.rowcount == 1

if __name__ == "__main__":
    initialize_database()

    with get_connection() as connection:
        connection.execute("""
            DELETE FROM notifications
            WHERE url = ?
        """, ("https://example.com/test-bca-notification.pdf",))

    print("Test notification removed.")