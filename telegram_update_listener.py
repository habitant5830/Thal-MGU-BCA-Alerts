import time
import requests

from telegram_sender import (
    BOT_TOKEN,
    API_SESSION,
    send_message,
    send_menu,
    edit_menu,
    delete_menu
)

from interactive_menu import open_main_menu, get_main_menu

from notification_menu import (
    build_notification_menu,
    build_course_duration_menu,
    build_exam_type_menu,
    build_notification_list
)

from resource_browser import (
    load_resources,
    build_semester_menu,
    build_subject_menu,
    build_resource_menu,
    build_question_paper_menu,
    build_syllabus_menu,
    get_navigation_state
)

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
RESOURCES = load_resources()

# Track which Telegram user owns each menu message.
MENU_OWNERS = {}

MENU_TIMEOUT = 600  # 10 minutes
MENU_ACTIVITY = {}

def register_menu_activity(chat_id, message_id):
    MENU_ACTIVITY[(chat_id, message_id)] = time.monotonic()

def cleanup_expired_menus():
    """Close menus that have been inactive for too long."""

    now = time.monotonic()

    for (chat_id, message_id), last_activity in list(MENU_ACTIVITY.items()):
        if now - last_activity >= MENU_TIMEOUT:

            edit_menu(
                chat_id,
                message_id,
                {
                    "text": (
                        "⌛ <b>This menu has expired.</b>\n\n"
                        "Send /thal to open a new menu."
                    ),
                    "reply_markup": {"inline_keyboard": []}
                },
                add_close=False
            )

            MENU_ACTIVITY.pop((chat_id, message_id), None)
            MENU_OWNERS.pop((chat_id, message_id), None)

def get_updates(offset=None):
    """Retrieve incoming Telegram updates using long polling."""

    if not BOT_TOKEN:
        raise RuntimeError("Telegram bot token is missing.")

    payload = {
        "timeout": 30,
        "allowed_updates": ["message", "callback_query"]
    }

    if offset is not None:
        payload["offset"] = offset

    response = requests.post(
        f"{API_URL}/getUpdates",
        json=payload,
        timeout=35
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(result.get("description", "Telegram API error"))

    return result["result"]


def answer_callback(callback_id, text=""):
    started = time.perf_counter()

    API_SESSION.post(
        f"{API_URL}/answerCallbackQuery",
        json={
            "callback_query_id": callback_id,
            "text": text
        },
        timeout=5
    ).raise_for_status()

    elapsed = (time.perf_counter() - started) * 1000
    print(f"[PERFORMANCE] Callback acknowledgement: {elapsed:.1f} ms")


def handle_callback(callback):
    """Handle resource navigation and main-menu callbacks."""

    callback_id = callback["id"]
    data = callback.get("data", "")

    message = callback["message"]
    chat_id = message["chat"]["id"]
    message_id = message["message_id"]

    user_id = callback["from"]["id"]
    owner_id = MENU_OWNERS.get((chat_id, message_id))

    if owner_id is not None and user_id != owner_id:
        answer_callback(
            callback_id,
            "This menu belongs to another user. Send /thal to open your own."
        )
        return

    register_menu_activity(chat_id, message_id)

    answer_callback(callback_id)
    
    if data == "menu:close":
        edit_menu(
            chat_id,
            message_id,
            {
                "text": (
                    "<b>❌ Menu closed.</b>\n\n"
                    "Send /thal whenever you want to open it again."
                ),
                "reply_markup": {
                    "inline_keyboard": []
                }
            },
            add_close=False
        )

        MENU_OWNERS.pop((chat_id, message_id), None)
        MENU_ACTIVITY.pop((chat_id, message_id), None)
        return

    if data == "menu:syllabus":
        edit_menu(chat_id, message_id, build_syllabus_menu(RESOURCES))
        return

    # Open the semester selection menu.
    if data == "menu:resources":
        menu = build_semester_menu(RESOURCES)
        edit_menu(chat_id, message_id, menu)
        return

    # Return to the main menu.
    if data == "menu:home":
        edit_menu(chat_id, message_id, get_main_menu())
        return

    # Open a registered navigation destination.
    if data.startswith("res:open:"):

        token = data.split(":", 2)[2]
        state = get_navigation_state(token)

        if state is None:
            send_message(
                chat_id,
                "This menu has expired. Please open /thal again."
            )
            return

        action = state["action"]

        if action == "semester":
            menu = build_subject_menu(
                RESOURCES,
                state["semester"]
            )

        elif action == "subject":
            menu = build_resource_menu(
                RESOURCES,
                state["semester"],
                state["subject"]
            )

        elif action in ("folder", "page"):
            menu = build_resource_menu(
                RESOURCES,
                state["semester"],
                state["subject"],
                folder=state.get("folder", ""),
                page=state.get("page", 0)
            )

        elif action == "subjects":
            menu = build_subject_menu(
                RESOURCES,
                state["semester"]
            )

        elif action == "question_papers":
            menu = build_question_paper_menu(
                RESOURCES,
                folder=state.get("folder", ""),
                page=state.get("page", 0)
            )

        else:
            send_message(chat_id, "Unknown navigation destination.")
            return

        edit_menu(chat_id, message_id, menu)
        return

    
    # Open the notification main menu.
    if data == "menu:notifications":
        edit_menu(
            chat_id,
            message_id,
            build_notification_menu()
        )
        return

    # Open course-duration categories.
    if data == "notif:course":
        edit_menu(
            chat_id,
            message_id,
            build_course_duration_menu()
        )
        return

    # Open examination-type categories.
    if data == "notif:exam":
        edit_menu(
            chat_id,
            message_id,
            build_exam_type_menu()
        )
        return

    
    # Latest notifications.
    if data.startswith("notif:latest:"):
        page = int(data.split(":")[2])

        edit_menu(
            chat_id,
            message_id,
            build_notification_list(
                page=0,
                title="Latest Notifications",
                pagination_mode="latest",
                back_callback="menu:notifications",
                show_pagination=False
            )
        )
        return

    # Notification history.
    if data.startswith("notif:history:"):
        page = int(data.split(":")[2])

        edit_menu(
            chat_id,
            message_id,
            build_notification_list(
                page=page,
                title="Notification History",
                pagination_mode="history",
                back_callback="menu:notifications"
            )
        )
        return

    # Course-duration notifications.
    if data.startswith("notif:duration:"):
        _, _, duration, page = data.split(":")

        edit_menu(
            chat_id,
            message_id,
            build_notification_list(
                page=int(page),
                title=f"{duration.replace('_', ' ').title()} BCA",
                course_duration=duration,
                pagination_mode="duration",
                back_callback="notif:course"
            )
        )
        return

    # Examination-type notifications.
    if data.startswith("notif:examtype:"):
        _, _, exam_type, page = data.split(":")

        edit_menu(
            chat_id,
            message_id,
            build_notification_list(
                page=int(page),
                title=f"{exam_type.title()} Notifications",
                exam_type=exam_type,
                pagination_mode="examtype",
                back_callback="notif:exam"
            )
        )
        return



def process_update(update):
    """Process incoming messages and inline keyboard callbacks."""

    message = update.get("message")

    if message:
        text = message.get("text", "").strip()
        chat_id = message["chat"]["id"]

        if not text.startswith("/"):
            return

        command = text.split()[0].split("@")[0].lower()

        if command in ("/start", "/thal", "/thal_start", "/thal_bot"):
            user_id = message["from"]["id"]
            message_id = open_main_menu(chat_id)

            MENU_OWNERS[(chat_id, message_id)] = user_id

            register_menu_activity(chat_id, message_id)

        elif command == "/thal_help":
            send_message(
                chat_id,
                "<b>Thal | MGU BCA Assistant</b>\n\n"
                "/thal - Open the main menu\n"
                "/thal_resources - Browse resources\n"
                "/thal_notifications - View notifications\n"
                "/thal_help - Show available commands"
            )

        elif command == "/thal_resources":
            user_id = message["from"]["id"]
            message_id = send_menu(
                chat_id,
                build_semester_menu(RESOURCES)
            )
            MENU_OWNERS[(chat_id, message_id)] = user_id

            register_menu_activity(chat_id, message_id)

        elif text == "/thal_notifications":
            menu = build_notification_menu()
            message_id = send_menu(chat_id, menu)

            if message_id:
                MENU_OWNERS[(chat_id, message_id)] = user_id
                register_menu_activity(chat_id, message_id)
                
            callback = update.get("callback_query")

    if callback:
        handle_callback(callback)

def run_listener():
    """Continuously listen for Telegram updates."""

    print("Thal Telegram listener started.")

    offset = None

    while True:
        try:
            cleanup_expired_menus()

            updates = get_updates(offset)

            for update in updates:
                offset = update["update_id"] + 1
                process_update(update)

        except Exception as error:
            print(f"Telegram listener error: {error}")
            time.sleep(5)


if __name__ == "__main__":
    run_listener()
