
from collector import collect_archive
from pdf_reader import extract_pdf_text
from classifier import classify_notification
from database import (
    initialize_database,
    save_notification,
    notification_exists
)

def run_monitor():
    initialize_database()

    notifications = collect_archive(max_pages=3)

    print(f"\nCollected {len(notifications)} notifications.")

    failed_count = 0

    for index, notification in enumerate(notifications, start=1):
        print(f"\nProcessing {index}/{len(notifications)}: {notification['title']}")
        
        if notification_exists(notification["url"]):
            print("Skipped: Already processed")
            continue

        try:
            pdf_text = extract_pdf_text(notification["url"])
            classification = classify_notification(notification, pdf_text)

            print(f"Classification: {classification}")
            
            if classification in ("direct_bca", "general_exam"):
                delivery_status = "pending"
            elif classification == "review":
                delivery_status = "review"
            else:
                delivery_status = "ignored"

            is_new = save_notification(
                notification,
                classification,
                delivery_status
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