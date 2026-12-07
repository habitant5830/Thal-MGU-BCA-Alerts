# 🎓 MGU BCA Academic Notification Bot

An automated Telegram bot for monitoring **Mahatma Gandhi University's (MGU) BCA academic notifications** and delivering relevant announcements directly to Telegram groups and channels.

Designed for MGU BCA students, class representatives, and academic communities who want to stay informed about examination schedules, timetables, academic notices, and other important university announcements without repeatedly checking the official website.

## ✨ What It Does

- Monitors MGU's official notification archive.
- Downloads and extracts text from PDF announcements.
- Identifies BCA-related academic notifications.
- Filters irrelevant announcements and flags uncertain ones for review.
- Delivers relevant notifications to configured Telegram groups and channels.
- Includes links to the original university PDF documents.
- Uses SQLite to track notifications and prevent duplicate deliveries.

## 🧪 Testing

You can run the bot locally using Python.

**1. Clone the repository**

```bash
git clone https://github.com/habitant5830/BCA-Automated-TG-Bot.git
cd BCA-Automated-TG-Bot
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

Use a private test group or channel when testing Telegram delivery.

**4. Run the bot**

```bash
python run_bot.py
```

Check the terminal output and your test Telegram destinations to verify notification collection and delivery.

## ⚙️ Automation

The bot runs automatically through GitHub Actions, triggered by cron-job.org every six hours.

SQLite state is maintained in a separate private repository to preserve notification history and delivery records between executions.

---

**Built with Python, SQLite, and the Telegram Bot API.**
