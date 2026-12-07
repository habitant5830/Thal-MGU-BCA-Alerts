from database import initialize_database
from monitor import run_monitor
from delivery_worker import (
    prepare_all_deliveries,
    process_pending_deliveries,
)

def run_cycle():
    print("\n========== MGU BCA BOT ==========")

    initialize_database()

    print("\n[1/3] Collecting MGU notifications...")

    try:
        run_monitor()
    except Exception as error:
        print(f"MGU collection failed: {error}")
        print("Continuing with previously saved notifications.")

    print("\n[2/3] Preparing Telegram deliveries...")
    prepare_all_deliveries()

    print("\n[3/3] Sending pending notifications...")
    process_pending_deliveries()

    print("\n========== CYCLE COMPLETE ==========")


if __name__ == "__main__":
    run_cycle()