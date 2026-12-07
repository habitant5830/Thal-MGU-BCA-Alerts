from telegram_sender import send_message, DESTINATIONS
from html import escape
from database import (
    get_pending_deliveries,
    prepare_deliveries,
    record_delivery_attempt,
    mark_delivery_delivered,
    mark_delivery_failed,
    initialize_database,
    get_pending_notifications,
)

def prepare_all_deliveries():
    notifications = get_pending_notifications()

    for notification in notifications:
        prepare_deliveries(
            notification["id"],
            DESTINATIONS
        )

    print(
        f"Prepared deliveries for {len(notifications)} notifications "
        f"across {len(DESTINATIONS)} destinations."
    )


def format_notification(notification):
    reference = escape(notification["reference"] or "Not specified")
    date = escape(notification["date"] or "Not specified")
    title = escape(notification["title"])
    url = escape(notification["url"], quote=True)

    exam_labels = {
        "theory": "Theory",
        "practical": "Practical",
        "general": "General",
        "unknown": "Unspecified",
    }

    course_labels = {
        "3_year": "3-Year",
        "4_year": "4-Year",
        "common": "Common",
        "unknown": "Unspecified",
    }

    exam_type = exam_labels.get(
        notification["exam_type"], "Unspecified"
    )

    course_duration = course_labels.get(
        notification["course_duration"], "Unspecified"
    )

    return (
        "🎓 <b>MGU BCA Academic Notification</b>\n\n"
        f"📌 <b>Type:</b> {exam_type}\n"
        f"📚 <b>Course:</b> {course_duration}\n\n"
        f"<b>Reference:</b> {reference}\n"
        f"<b>Date:</b> {date}\n\n"
        f"<b>{title}</b>\n\n"
        f'📄 <a href="{url}">View Official Notification (PDF)</a>'
    )


def process_pending_deliveries(limit=None):
    deliveries = get_pending_deliveries()

    if limit is not None:
        deliveries = deliveries[:limit]

    print(f"Pending deliveries: {len(deliveries)}")

    delivered_count = 0
    failed_count = 0

    for delivery in deliveries:
        delivery_id = delivery["delivery_id"]
        chat_id = delivery["destination_id"]

        message = format_notification(delivery)

        record_delivery_attempt(delivery_id)

        try:
            message_id = send_message(chat_id, message)

            mark_delivery_delivered(
                delivery_id,
                message_id
            )

            delivered_count += 1
            print(f"Delivered to {chat_id}: {delivery['title']}")

        except Exception as error:
            mark_delivery_failed(delivery_id, error)

            failed_count += 1
            print(f"Delivery failed for {chat_id}: {error}")

    print("\nDelivery summary")
    print(f"Successful: {delivered_count}")
    print(f"Failed: {failed_count}")

if __name__ == "__main__":
    initialize_database()
    process_pending_deliveries()