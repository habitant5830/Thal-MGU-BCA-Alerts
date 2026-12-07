# 🎓 MGU BCA Academic Notification Bot

An automated Telegram bot that monitors **Mahatma Gandhi University's (MGU) BCA academic notifications** and delivers relevant announcements directly to configured Telegram groups and channels.

Designed for MGU BCA students, class representatives, and academic communities who want to stay informed about examination schedules, timetables, academic notices, and other important university announcements without repeatedly checking the official website.

## ✨ What It Does

- Monitors MGU's official examination notification archives.
- Collects announcements from general, theory, and practical examination archives.
- Downloads and extracts text from PDF announcements.
- Identifies BCA-related academic notifications.
- Distinguishes between 3-year and 4-year BCA programmes where identifiable.
- Filters irrelevant announcements and flags uncertain ones for review.
- Delivers relevant notifications to multiple configured Telegram groups and channels.
- Includes links to the original university PDF documents.
- Uses SQLite to track notifications and prevent duplicate deliveries.

## 🧪 Local Setup

You can run the bot locally using Python.

**1. Clone the repository**

```bash
git clone https://github.com/habitant5830/Thal-MGU-BCA-Alerts.git
cd Thal-MGU-BCA-Alerts
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

**3. Configure environment variables**

Create a `.env` file in the project directory:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_DESTINATIONS=your_group_id,your_channel_id
```

`TELEGRAM_DESTINATIONS` accepts multiple Telegram chat IDs or channel usernames, separated by commas.

Make sure the bot has permission to send messages in every configured destination.

**4. Run the bot**

```bash
python run_bot.py
```

Check the terminal output and your Telegram destinations to verify notification collection and delivery.

Use private test groups or channels when testing Telegram delivery.

## ⚙️ Automation

The bot runs automatically through GitHub Actions, triggered by cron-job.org every six hours.

SQLite state is maintained in a separate private repository to preserve notification history and delivery records between executions.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

**Built with Python, SQLite, and the Telegram Bot API.**
