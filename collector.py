import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from database import notification_exists

BASE_URL = "https://www.mgu.ac.in"
ARCHIVE_URL = f"{BASE_URL}/exam-category/exam-notifications/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MGU-BCA-Monitor/1.0)"
}

MAX_RETRIES = 3
RETRY_DELAY = 3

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

def fetch_notifications(page_url):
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
            "url": urljoin(page_url, document["href"])
        })

    return notifications

def discover_total_pages():
    response = fetch_page(ARCHIVE_URL)

    soup = BeautifulSoup(response.text, "html.parser")
    content = soup.select_one(".inner-cnt-area")

    if content is None:
        raise RuntimeError("Archive content container missing.")

    total_pages = 1

    for link in content.find_all("a", href=True):
        href = link["href"].rstrip("/")

        if "/exam-notifications/list/" in href:
            try:
                page_number = int(href.split("/")[-1])
                total_pages = max(total_pages, page_number)
            except ValueError:
                continue

    return total_pages

def collect_archive(max_pages=None):
    total_pages = discover_total_pages()

    if max_pages is None:
        max_pages = total_pages

    max_pages = min(max_pages, total_pages)

    all_notifications = []

    for page in range(1, max_pages + 1):
        if page > 1:
            time.sleep(1)
        if page == 1:
            page_url = ARCHIVE_URL
        else:
            page_url = urljoin(ARCHIVE_URL, f"list/{page}/")

        print(f"Collecting page {page}/{max_pages}...")

        notifications = fetch_notifications(page_url)

        new_notifications = [
            notification
            for notification in notifications
            if not notification_exists(notification["url"])
        ]

        all_notifications.extend(new_notifications)

    return all_notifications

if __name__ == "__main__":
    notifications = collect_archive(max_pages=3)

    keywords = [
        "ugp",
        "undergraduate",
        "common course",
        "all programmes",
        "all ug",
        "cbc",
        "cbcss",
    ]

    print("\nPotential general undergraduate notices:\n")

    for notice in notifications:
        text = (
            notice["reference"] + " " +
            notice["title"]
        ).lower()

        matched = [
            keyword for keyword in keywords
            if keyword in text
        ]

        if matched:
            print("Date:", notice["date"])
            print("Matched:", ", ".join(matched))
            print("Title:", notice["title"])
            print("-" * 80)