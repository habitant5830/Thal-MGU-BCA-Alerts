import os
from dotenv import load_dotenv
import requests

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

    response = requests.post(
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