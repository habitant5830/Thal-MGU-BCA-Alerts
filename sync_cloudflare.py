import json
import os
import sqlite3
import urllib.request
import urllib.error

DATABASE = "bca_bot.db"

ACCOUNT_ID = "df948cf04ccfef5c21fbf37c50ca738e"
DATABASE_ID = "e32d7aea-05ae-4f7f-a0f5-8bbbdd045bf7"

API_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]

API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/d1/database/{DATABASE_ID}/query"
)

def query_d1(sql, params=None):
    payload = json.dumps({
        "sql": sql,
        "params": params or []
    }).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {API_TOKEN}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("success"):
        raise RuntimeError(f"D1 query failed: {result}")

    return result

def sync_notifications():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    notifications = connection.execute("""
        SELECT
            id,
            reference,
            date,
            title,
            url,
            classification,
            discovered_at,
            exam_type,
            course_duration
        FROM notifications
        WHERE classification = 'direct_bca'
    """).fetchall()

    connection.close()

    print(f"Found {len(notifications)} BCA notifications.")

    sql = """
        INSERT INTO notifications (
            id, reference, date, title, url,
            classification, discovered_at,
            exam_type, course_duration
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            reference = excluded.reference,
            date = excluded.date,
            title = excluded.title,
            url = excluded.url,
            classification = excluded.classification,
            discovered_at = excluded.discovered_at,
            exam_type = excluded.exam_type,
            course_duration = excluded.course_duration
    """

    for notification in notifications:
        query_d1(sql, list(notification))

    print(f"Successfully synchronized {len(notifications)} notifications.")

if __name__ == "__main__":
    sync_notifications()