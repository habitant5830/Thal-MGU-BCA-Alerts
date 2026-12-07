
import hashlib
import requests
import pymupdf
import time


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MGU-BCA-Monitor/1.0)"
}

MAX_RETRIES = 3
RETRY_DELAY = 3


def extract_pdf_data(pdf_url):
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

            pdf_bytes = response.content
            break

        except (requests.RequestException, ValueError):
            if attempt == MAX_RETRIES:
                raise

            print(
                f"Download failed. Retrying "
                f"({attempt}/{MAX_RETRIES})..."
            )
            time.sleep(RETRY_DELAY)

    pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()

    document = pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        pages = [
            page.get_text()
            for page in document
        ]

        pdf_text = "\n".join(pages)

    finally:
        document.close()

    return {
        "text": pdf_text,
        "pdf_sha256": pdf_sha256,
    }


def extract_pdf_text(pdf_url):
    return extract_pdf_data(pdf_url)["text"]
