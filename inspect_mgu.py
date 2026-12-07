
import requests
from bs4 import BeautifulSoup

URL = "https://www.mgu.ac.in/exam-category/exam-notifications"

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=20
)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")
content = soup.select_one(".inner-cnt-area")

pdf_link = content.find(
    "a",
    href=lambda href: href and ".pdf" in href.lower()
)

if pdf_link is None:
    raise RuntimeError("No PDF links found.")

print("FIRST NOTIFICATION STRUCTURE\n")

parent = pdf_link

for level in range(1, 7):
    parent = parent.parent

    if parent is None:
        break

    print(f"\n--- Parent level {level} ---")
    print("Tag:", parent.name)
    print("Classes:", parent.get("class"))
    print("ID:", parent.get("id"))
    print("Text:", parent.get_text(" ", strip=True)[:700])

    print("HTML:")
    print(parent.prettify()[:1200])

print("\nPAGINATION LINKS\n")

for link in content.find_all("a", href=True):
    text = link.get_text(" ", strip=True)
    href = link["href"]

    if "list/" in href or "next" in text.lower():
        print(text, "->", href)
