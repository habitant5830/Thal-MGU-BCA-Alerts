
from collector import collect_archive
from classifier import classify_notification
from pdf_reader import extract_pdf_text


notifications = collect_archive(max_pages=10)

for notice in notifications:
    text = (
        notice["reference"] + " " +
        notice["title"]
    )

    if not any(word in text.lower() for word in [
        "bca",
        "all examinations",
        "all the examinations",
        "rescheduled",
        "postponement",
    ]):
        continue

    print(f'\n{notice["date"]} | {notice["title"]}')

    try:
        pdf_text = extract_pdf_text(notice["url"])
        result = classify_notification(notice, pdf_text)
        print(f"Classification: {result}")

    except Exception as error:
        print(f"PDF inspection failed: {error}")
