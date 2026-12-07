import os
from datetime import datetime, timedelta, timezone
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from database import notification_exists


BASE_URL = "https://www.mgu.ac.in"

ARCHIVES = {
    "general": f"{BASE_URL}/exam-category/exam-notifications/",
    "theory": f"{BASE_URL}/exam-category/time-table-for-theory-examinations/",
    "practical": f"{BASE_URL}/exam-category/time-table-for-practicals/",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MGU-BCA-Monitor/1.0)"
}

MAX_RETRIES = 3
RETRY_DELAY = 3

MAX_NOTIFICATION_AGE_HOURS = int(
    os.getenv("NOTIFICATION_MAX_AGE_HOURS", "72")
)


def is_recent_notification(date_text):
    if not date_text:
        return False

    formats = (
        "%d - %B - %Y",
        "%d %B %Y",
        "%d-%m-%Y",
        "%d/%m/%Y",
    )

    published_date = None

    for date_format in formats:
        try:
            published_date = datetime.strptime(
                date_text.strip(),
                date_format
            ).replace(
                tzinfo=timezone(timedelta(hours=5, minutes=30))
            )
            break
        except ValueError:
            continue

    if published_date is None:
        print(f"Skipped: Unrecognized publication date: {date_text}")
        return False

    age = datetime.now(timezone.utc) - published_date

    return timedelta(0) <= age <= timedelta(
        hours=MAX_NOTIFICATION_AGE_HOURS
    )

def fetch_page(url):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=20
            )

            response.raise_for_status()
            return response

        except requests.RequestException:
            if attempt == MAX_RETRIES:
                raise

            print(
                f"Request failed. Retrying "
                f"({attempt}/{MAX_RETRIES})..."
            )
            time.sleep(RETRY_DELAY)


def fetch_notifications(page_url, archive_type):
    response = fetch_page(page_url)

    soup = BeautifulSoup(response.text, "html.parser")
    content = soup.select_one(".inner-cnt-area")

    if content is None:
        raise RuntimeError(f"Content container missing: {page_url}")

    notifications = []

    for item in content.select(".exam-nbx"):
        heading = item.find("h3")
        date = item.find("span")
        document = item.select_one("a.read-more[href]")

        if not heading or not document:
            continue

        notifications.append({
            "reference": heading.get_text(" ", strip=True),
            "date": date.get_text(" ", strip=True) if date else None,
            "title": document.get_text(" ", strip=True),
            "url": urljoin(page_url, document["href"]),
            "archive_type": archive_type,
        })

    return notifications


def discover_total_pages(archive_url):
    response = fetch_page(archive_url)

    soup = BeautifulSoup(response.text, "html.parser")
    content = soup.select_one(".inner-cnt-area")

    if content is None:
        raise RuntimeError(
            f"Archive content container missing: {archive_url}"
        )

    total_pages = 1

    for link in content.find_all("a", href=True):
        href = link["href"].rstrip("/")

        if "/list/" in href:
            try:
                page_number = int(href.split("/")[-1])
                total_pages = max(total_pages, page_number)
            except ValueError:
                continue

    return total_pages


def collect_archive(archive_type="general", max_pages=None):
    if archive_type not in ARCHIVES:
        raise ValueError(f"Unknown archive type: {archive_type}")

    archive_url = ARCHIVES[archive_type]

    total_pages = discover_total_pages(archive_url)

    if max_pages is None:
        max_pages = total_pages

    max_pages = min(max_pages, total_pages)

    all_notifications = []

    for page in range(1, max_pages + 1):
        if page > 1:
            time.sleep(1)

        if page == 1:
            page_url = archive_url
        else:
            page_url = urljoin(archive_url, f"list/{page}/")

        print(
            f"Collecting {archive_type} archive "
            f"page {page}/{max_pages}..."
        )

        notifications = fetch_notifications(
            page_url,
            archive_type
        )

        new_notifications = []

        stale_count = 0
        duplicate_count = 0

        for notification in notifications:
            print(
                f"  Date check: {notification['date']} | "
                f"Title: {notification['title'][:70]}"
            )
            if not is_recent_notification(notification["date"]):
                stale_count += 1
                continue

            if notification_exists(notification["url"]):
                duplicate_count += 1
                continue

            new_notifications.append(notification)

        print(
            f"  Found: {len(notifications)} | "
            f"Stale: {stale_count} | "
            f"Already processed: {duplicate_count} | "
            f"New: {len(new_notifications)}"
        )

        all_notifications.extend(new_notifications)

    return all_notifications


def collect_all_archives(max_pages=None):
    all_notifications = []

    for archive_type in ARCHIVES:
        try:
            notifications = collect_archive(
                archive_type,
                max_pages
            )

            all_notifications.extend(notifications)

        except Exception as error:
            print(
                f"Failed to collect {archive_type} archive: {error}"
            )

    return all_notifications


if __name__ == "__main__":
    notifications = collect_all_archives(max_pages=3)

    print(f"\nCollected {len(notifications)} new notifications.")

    for notice in notifications:
        print(
            f"[{notice['archive_type']}] "
            f"{notice['date']} | {notice['title']}"
        )
