import re
import hashlib
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone

DATABASE_PATH = Path(__file__).parent / "bca_bot.db"

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def canonicalize_url(url):
    parts = urlsplit(url.strip())

    tracking_parameters = {
        "fbclid",
        "gclid",
    }

    query = [
        (key, value)
        for key, value in parse_qsl(parts.query)
        if (
            key.lower() not in tracking_parameters
            and not key.lower().startswith("utm_")
            and not re.fullmatch(r"x\d+", key.lower())
        )
    ]

    return urlunsplit((
        parts.scheme.lower(),
        parts.netloc.lower(),
        parts.path,
        urlencode(sorted(query)),
        ""
    ))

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

        if "canonical_url" not in columns:
            connection.execute("""
                ALTER TABLE notifications
                ADD COLUMN canonical_url TEXT
            """)

        if "pdf_sha256" not in columns:
            connection.execute("""
                ALTER TABLE notifications
                ADD COLUMN pdf_sha256 TEXT
            """)

        if "content_hash" not in columns:
            connection.execute("""
                ALTER TABLE notifications
                ADD COLUMN content_hash TEXT
            """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_notifications_canonical_url
            ON notifications(canonical_url)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_notifications_pdf_sha256
            ON notifications(pdf_sha256)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_notifications_content_hash
            ON notifications(content_hash)
        """)

        existing_urls = connection.execute("""
            SELECT id, url
            FROM notifications
        """).fetchall()

        for row in existing_urls:
            connection.execute("""
                UPDATE notifications
                SET canonical_url = ?
                WHERE id = ?
            """, (
                canonicalize_url(row["url"]),
                row["id"]
            ))

def expire_stale_notifications(max_age_hours=72):
    formats = (
        "%d - %B - %Y",
        "%d %B %Y",
        "%d-%m-%Y",
        "%d/%m/%Y",
    )

    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    cutoff = now - timedelta(hours=max_age_hours)

    with get_connection() as connection:
        pending = connection.execute("""
            SELECT id, date
            FROM notifications
            WHERE delivery_status = 'pending'
        """).fetchall()

        expired_ids = []

        for notification in pending:
            published_date = None

            for date_format in formats:
                try:
                    published_date = datetime.strptime(
                        (notification["date"] or "").strip(),
                        date_format
                    ).replace(tzinfo=ist)
                    break
                except ValueError:
                    continue

            if published_date is None or published_date < cutoff:
                expired_ids.append(notification["id"])

        for notification_id in expired_ids:
            connection.execute("""
                UPDATE notification_deliveries
                SET status = 'expired'
                WHERE notification_id = ?
                AND status = 'pending'
            """, (notification_id,))

            connection.execute("""
                UPDATE notifications
                SET delivery_status = 'expired'
                WHERE id = ?
                AND delivery_status = 'pending'
            """, (notification_id,))

    print(f"Expired {len(expired_ids)} stale notifications.")

def normalize_content_hash(pdf_text):
    normalized = " ".join(
        pdf_text.split()
    ).casefold()

    if len(normalized) < 100:
        return None

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()

def save_notification(
    notification,
    result,
    delivery_status="pending",
    pdf_sha256=None,
    content_hash=None
):
    with get_connection() as connection:
        canonical_url = canonicalize_url(notification["url"])

        duplicate = connection.execute("""
            SELECT id
            FROM notifications
            WHERE canonical_url = ?
               OR (? IS NOT NULL AND pdf_sha256 = ?)
               OR (? IS NOT NULL AND content_hash = ?)
            LIMIT 1
        """, (
            canonical_url,
            pdf_sha256, pdf_sha256,
            content_hash, content_hash
        )).fetchone()

        if duplicate:
            return False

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
                course_duration,
                canonical_url,
                pdf_sha256,
                content_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            notification.get("reference"),
            notification.get("date"),
            notification["title"],
            notification["url"],
            result["classification"],
            datetime.now(timezone.utc).isoformat(),
            delivery_status,
            result["exam_type"],
            result["course_duration"],
            canonical_url,
            pdf_sha256,
            content_hash
        ))

        return cursor.rowcount == 1

def notification_exists(url):
    canonical_url = canonicalize_url(url)

    with get_connection() as connection:
        result = connection.execute("""
            SELECT 1
            FROM notifications
            WHERE canonical_url = ?
            LIMIT 1
        """, (canonical_url,)).fetchone()

        return result is not None

def get_all_notifications(
    limit=20,
    offset=0,
    course_duration=None,
    exam_type=None
):
    query = """
        SELECT *
        FROM notifications
        WHERE classification = 'direct_bca'
    """

    parameters = []

    if course_duration:
        query += " AND course_duration = ?"
        parameters.append(course_duration)

    if exam_type:
        query += " AND exam_type = ?"
        parameters.append(exam_type)

    query += """
        ORDER BY discovered_at DESC
        LIMIT ? OFFSET ?
    """

    parameters.extend([limit, offset])

    with get_connection() as connection:
        return connection.execute(
            query,
            parameters
        ).fetchall()
        
def get_pending_notifications():
    with get_connection() as connection:
        return connection.execute("""
            SELECT *
            FROM notifications
            WHERE delivery_status = 'pending'
            AND classification = 'direct_bca'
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
            AND n.classification = 'direct_bca'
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