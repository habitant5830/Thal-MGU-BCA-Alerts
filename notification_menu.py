from database import get_all_notifications
from delivery_worker import format_notification


def get_notifications_page(
    page=0,
    page_size=5,
    course_duration=None,
    exam_type=None
):
    offset = page * page_size

    notifications = get_all_notifications(
        limit=page_size + 1,
        offset=offset,
        course_duration=course_duration,
        exam_type=exam_type
    )

    has_next = len(notifications) > page_size

    return {
        "items": notifications[:page_size],
        "page": page,
        "has_next": has_next
    }


def build_notification_list(
    page=0,
    title="MGU BCA Notifications",
    course_duration=None,
    exam_type=None,
    back_callback="menu:notifications",
    show_pagination=True,
    pagination_mode="history",
):
    """Build a paginated notification listing."""

    result = get_notifications_page(
        page=page,
        course_duration=course_duration,
        exam_type=exam_type
    )

    notifications = result["items"]
    keyboard = []

    for notification in notifications:
        keyboard.append([{
            "text": f"📄 {notification['title'][:55]}",
            "url": notification["url"]
        }])

    navigation = []

    duration = course_duration or "-"
    exam = exam_type or "-"

    if pagination_mode == "duration":
        prefix = f"notif:duration:{course_duration}"

    elif pagination_mode == "examtype":
        prefix = f"notif:examtype:{exam_type}"

    elif pagination_mode == "latest":
        prefix = "notif:latest"

    else:
        prefix = "notif:history"

    navigation = []

    if show_pagination and page > 0:
        navigation.append({
            "text": "⬅️ Previous",
            "callback_data": f"{prefix}:{page - 1}"
        })

    if show_pagination and result["has_next"]:
        navigation.append({
            "text": "Next ➡️",
            "callback_data": f"{prefix}:{page + 1}"
        })

    if navigation:
        keyboard.append(navigation)

    keyboard.append([{
        "text": "🔙 Back",
        "callback_data": back_callback
    }])

    keyboard.append([{
        "text": "🏠 Home",
        "callback_data": "menu:home"
    }])

    if notifications:
        description = (
            f"Page {page + 1}\n"
            f"Showing {len(notifications)} notifications:"
        )
    else:
        description = "No notifications found in this category."

    return {
        "text": (
            f"<b>🔔 {title}</b>\n\n"
            f"{description}"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }



def build_notification_menu():
    """Build the main notification navigation menu."""

    keyboard = [
        [{
            "text": "🆕 Latest Notifications",
            "callback_data": "notif:latest:0"
        }],
        [{
            "text": "📚 Browse by Course Duration",
            "callback_data": "notif:course"
        }],
        [{
            "text": "📝 Browse by Examination Type",
            "callback_data": "notif:exam"
        }],
        [{
            "text": "🗂 Notification History",
            "callback_data": "notif:history:0"
        }],
        [{
            "text": "🏠 Home",
            "callback_data": "menu:home"
        }]
    ]

    return {
        "text": (
            "<b>🔔 MGU BCA Notifications</b>\n\n"
            "Browse official university notifications "
            "using the sections below:"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }


def build_course_duration_menu():
    """Build the course-duration selection menu."""

    categories = [
        ("🎓 Three-year BCA", "3_year"),
        ("🎓 Four-year BCA", "4_year"),
        ("📚 Common", "common"),
        ("❔ Unspecified", "unknown")
    ]

    keyboard = []

    for label, value in categories:
        keyboard.append([{
            "text": label,
            "callback_data": f"notif:duration:{value}:0"
        }])

    keyboard.append([{
        "text": "🔙 Back",
        "callback_data": "menu:notifications"
    }])

    keyboard.append([{
        "text": "🏠 Home",
        "callback_data": "menu:home"
    }])

    return {
        "text": (
            "<b>📚 Course Duration</b>\n\n"
            "Choose your BCA programme:"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }


def build_exam_type_menu():
    """Build the examination-type selection menu."""

    categories = [
        ("📝 Theory Examinations", "theory"),
        ("🔬 Practical Examinations", "practical"),
        ("📢 General Notifications", "general"),
        ("❔ Unspecified", "unknown")
    ]

    keyboard = []

    for label, value in categories:
        keyboard.append([{
            "text": label,
            "callback_data": f"notif:examtype:{value}:0"
        }])

    keyboard.append([{
        "text": "🔙 Back",
        "callback_data": "menu:notifications"
    }])

    keyboard.append([{
        "text": "🏠 Home",
        "callback_data": "menu:home"
    }])

    return {
        "text": (
            "<b>📝 Examination Type</b>\n\n"
            "Choose a notification category:"
        ),
        "reply_markup": {
            "inline_keyboard": keyboard
        }
    }
