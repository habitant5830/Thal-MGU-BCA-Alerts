import os
from dotenv import load_dotenv
import requests
import time

API_SESSION = requests.Session()

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

DESTINATIONS = [
    chat_id.strip()
    for chat_id in os.getenv("TELEGRAM_DESTINATIONS", "").split(",")
    if chat_id.strip()
]

def send_message(chat_id, message):
    if not BOT_TOKEN:
        raise RuntimeError("Telegram bot token is missing.")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    response = API_SESSION.post(
        url,
        json={
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        },
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(
            f"Telegram API error: {result.get('description', 'Unknown error')}"
        )

    return result["result"]["message_id"]

def add_close_button(menu):
    """Ensure every menu has one Close button."""

    keyboard = menu["reply_markup"]["inline_keyboard"]

    keyboard[:] = [
        row for row in keyboard
        if not any(
            button.get("callback_data") == "menu:close"
            for button in row
        )
    ]

    keyboard.append([{
        "text": "❌ Close",
        "callback_data": "menu:close"
    }])

    return menu

def send_menu(chat_id, menu):
    """Send a Telegram message with an inline keyboard."""

    if not BOT_TOKEN:
        raise RuntimeError("Telegram bot token is missing.")

    menu = add_close_button(menu)

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    response = API_SESSION.post(
        url,
        json={
            "chat_id": chat_id,
            "text": menu["text"],
            "parse_mode": "HTML",
            "reply_markup": menu["reply_markup"],
            "disable_web_page_preview": True
        },
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(
            f"Telegram API error: {result.get('description', 'Unknown error')}"
        )

    return result["result"]["message_id"]

def edit_menu(chat_id, message_id, menu, add_close=True):
    """Update an existing Telegram inline menu."""
    
    started = time.perf_counter()

    if not BOT_TOKEN:
        raise RuntimeError("Telegram bot token is missing.")

    if add_close:
        menu = add_close_button(menu)

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageText"

    response = API_SESSION.post(
        url,
        json={
            "chat_id": chat_id,
            "message_id": message_id,
            "text": menu["text"],
            "parse_mode": "HTML",
            "reply_markup": menu["reply_markup"],
            "disable_web_page_preview": True
        },
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(
            f"Telegram API error: {result.get('description', 'Unknown error')}"
        )

    elapsed = (time.perf_counter() - started) * 1000
    print(f"[PERFORMANCE] Menu update: {elapsed:.1f} ms")

    return result["result"]

def delete_menu(chat_id, message_id):
    """Delete a Telegram menu message."""

    if not BOT_TOKEN:
        raise RuntimeError("Telegram bot token is missing.")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/deleteMessage"

    response = API_SESSION.post(
        url,
        json={
            "chat_id": chat_id,
            "message_id": message_id
        },
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise RuntimeError(
            f"Telegram API error: {result.get('description', 'Unknown error')}"
        )

    return result["result"]

if __name__ == "__main__":
    for chat_id in DESTINATIONS:
        try:
            message_id = send_message(
                chat_id,
                "BCA Automated Bot: Telegram delivery test successful."
            )

            print(f"Delivered to {chat_id}. Message ID: {message_id}")

        except Exception as error:
            print(f"Failed to deliver to {chat_id}: {error}")