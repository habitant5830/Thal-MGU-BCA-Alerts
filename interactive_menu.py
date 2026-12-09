from telegram_sender import send_menu

MAIN_MENU_TEXT = (
    "<b>Welcome to Thal | MGU BCA Assistant</b>\n\n"
    "Your academic companion for MGU BCA resources "
    "and university notifications.\n\n"
    "Choose a section below:"
)


def get_main_menu():
    """Return the main menu text and Telegram inline keyboard."""

    keyboard = {
        "inline_keyboard": [
            [
                {
                    "text": "📚 Resources",
                    "callback_data": "menu:resources"
                }
            ],
            [
                {
                    "text": "🔔 Notifications",
                    "callback_data": "menu:notifications"
                }
            ],
            [
                {
                    "text": "❌ Close", 
                    "callback_data": "menu:close"
                }
            ]
        ]
    }

    return {
        "text": MAIN_MENU_TEXT,
        "reply_markup": keyboard
    }

def open_main_menu(chat_id):
    """Display the Thal main menu in a Telegram chat."""

    menu = get_main_menu()
    return send_menu(chat_id, menu)