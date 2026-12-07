
import requests
import pymupdf
import time


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MGU-BCA-Monitor/1.0)"
}

MAX_RETRIES = 3
RETRY_DELAY = 3


def extract_pdf_text(pdf_url):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                pdf_url,
                headers=HEADERS,
                timeout=30
            )

            response.raise_for_status()

            if not response.content.startswith(b"%PDF"):
                raise ValueError(f"Invalid PDF response: {pdf_url}")

            break

        except (requests.RequestException, ValueError):
            if attempt == MAX_RETRIES:
                raise

            print(
                f"Download failed. Retrying "
                f"({attempt}/{MAX_RETRIES})..."
            )
            time.sleep(RETRY_DELAY)

    document = pymupdf.open(
        stream=response.content,
        filetype="pdf"
    )

    pages = []

    for page in document:
        pages.append(page.get_text())

    document.close()

    return "\n".join(pages)
