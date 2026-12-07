from collector import collect_all_archives
from pdf_reader import extract_pdf_data
from classifier import classify_notification
from database import (
    initialize_database,
    save_notification,
    notification_exists,
    normalize_content_hash,
)

def run_monitor():
    initialize_database()

    notifications = collect_all_archives(max_pages=3)

    print(f"\nCollected {len(notifications)} notifications.")

    failed_count = 0

    for index, notification in enumerate(notifications, start=1):
        print(f"\nProcessing {index}/{len(notifications)}: {notification['title']}")
        
        if notification_exists(notification["url"]):
            print("Skipped: Already processed")
            continue

        try:
            pdf_data = extract_pdf_data(notification["url"])
            pdf_text = pdf_data["text"]

            pdf_sha256 = pdf_data["pdf_sha256"]
            content_hash = normalize_content_hash(pdf_text)
            result = classify_notification(notification, pdf_text)

            print(f"Classification: {result['classification']}")
            print(f"Exam type: {result['exam_type']}")
            print(f"Course duration: {result['course_duration']}")

            if result["classification"] == "direct_bca":
                delivery_status = "pending"
            elif result["classification"] == "review":
                delivery_status = "review"
            else:
                delivery_status = "ignored"

            is_new = save_notification(
                notification,
                result,
                delivery_status,
                pdf_sha256=pdf_sha256,
                content_hash=content_hash
            )

            if is_new:
                print(f"Saved: {delivery_status}")
            else:
                print("Skipped: Already exists")

        except Exception as error:
            failed_count += 1
            print(f"Failed to process PDF: {error}")
            continue
    
    print(f"\nMonitoring complete. Failed PDFs: {failed_count}")

if __name__ == "__main__":
    run_monitor()