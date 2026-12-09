# 🎓 MGU BCA Academic Notification Bot

An automated Telegram bot for monitoring **Mahatma Gandhi University's (MGU) BCA academic notifications** and delivering relevant announcements to configured Telegram groups and channels.

The bot also provides an interactive Telegram interface for browsing academic resources, previous question papers, syllabus documents, curriculum, and university notifications.

Built for MGU BCA students and academic communities who want convenient access to important academic updates and learning materials.

## ✨ Features

### 🔔 Automated Notifications

- Monitors MGU's official examination notification archives.
- Collects announcements from general, theory, and practical examination archives.
- Downloads PDF announcements and extracts their text.
- Identifies BCA-related academic notifications.
- Distinguishes between three-year and four-year BCA programmes where identifiable.
- Filters irrelevant announcements and flags uncertain classifications.
- Delivers relevant notifications to multiple configured Telegram groups and channels.
- Includes links to original university documents.
- Uses SQLite for notification tracking and duplicate prevention.

### 📚 Interactive Resource Browser

- Access academic resources through the `/thal` command.
- Browse resources semester by semester.
- Navigate subjects and nested folder structures.
- Access previous question papers and syllabus documents.
- Open the BCA curriculum directly.
- Browse resources through paginated menus.
- Open documents using their original MEGA links.

### 🗂 Notification Browser

- View the five latest notifications.
- Browse notification history with pagination.
- Filter notifications by course duration.
- Browse notifications by examination type.
- Navigate between categories without reopening the main menu.

### 🔒 Menu Management

- Restricts menu interactions to the user who opened each menu.
- Automatically expires inactive menus after 10 minutes.
- Resets the inactivity timer when users navigate.
- Removes buttons from expired menus.
- Supports manual menu closing.
- Allows users to reopen menus whenever needed.

## 🧰 Technology

- **Python** — Notification collection, classification and automation.
- **SQLite** — Local notification database and delivery tracking.
- **Cloudflare Workers** — Interactive Telegram bot webhook.
- **Cloudflare D1** — Persistent resource, notification and menu-session storage.
- **Telegram Bot API** — Notifications and interactive menus.
- **GitHub Actions** — Automated notification processing and database synchronization.
- **cron-job.org** — Scheduled triggering of GitHub Actions.
- **MEGA** — Academic resource storage and document access.

## 🏗 Architecture

The project uses two separate components:

**Automated notification system**

1. Collects announcements from MGU's official website.
2. Extracts and classifies notification content.
3. Prevents duplicate deliveries using SQLite.
4. Sends relevant announcements to configured Telegram destinations.
5. Saves the updated database to a separate private state repository.
6. Synchronizes BCA notification records to Cloudflare D1.

**Interactive Telegram system**

1. Receives Telegram updates through a Cloudflare Worker webhook.
2. Processes commands and inline keyboard callbacks.
3. Retrieves resources and notifications from Cloudflare D1.
4. Maintains menu ownership and inactivity state in D1.
5. Automatically expires inactive menus using a Cloudflare Cron Trigger.

The two components operate independently.

## 🚀 Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/habitant5830/Thal-MGU-BCA-Alerts.git
cd Thal-MGU-BCA-Alerts
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project directory:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_DESTINATIONS=your_group_id,your_channel_id
```

`TELEGRAM_DESTINATIONS` accepts multiple Telegram chat IDs or channel usernames separated by commas.

Make sure the bot has permission to send messages in every configured destination.

Keep credentials private. Never commit `.env` files, API tokens, or other secrets to GitHub.

## ⚙️ Running the Notification Bot

Run the notification collection and delivery process:

```bash
python run_bot.py
```

The script collects and processes announcements using the configured notification database.

The interactive Telegram service is hosted separately through Cloudflare Workers. A persistent local Python listener is not required for the deployed interactive bot.

## ⏱️ Automation and Synchronization

The notification system runs through GitHub Actions, triggered by cron-job.org.

SQLite state is maintained in a separate private repository to preserve notification history and delivery records between executions.

After notification processing, `sync_cloudflare.py` synchronizes BCA-related notification records with Cloudflare D1.

The synchronization uses a Cloudflare API token stored securely in GitHub Actions secrets.

The interactive Telegram bot runs independently through a Cloudflare Worker webhook. Its menu expiration is handled by a Cloudflare Cron Trigger.

## 📁 Academic Resources

Academic documents are maintained in a separate MEGA resource archive.

A structured resource catalogue organizes documents by semester, subject, category and folder hierarchy. Resource metadata is stored in Cloudflare D1, while the original documents remain hosted on MEGA.

This keeps the academic resource archive separate from the notification collection and delivery system.

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

**Built with Python, SQLite, Cloudflare and the Telegram Bot API.**
