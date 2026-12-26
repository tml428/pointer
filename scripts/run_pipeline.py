import logging
import sys
from app.database import SessionLocal
from app.services.deal_detector import find_recent_deals
from app.services.ingestion import ingest_all_active_routes
from app.services.notifier import dispatch_deal_alerts

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

def main():
    db = SessionLocal()
    try:
        saved = ingest_all_active_routes(db)
        logging.info(f"Step 1 Complete: Saved {saved} snapshots.")

        deals = find_recent_deals(db, lookback_hours=6, min_discount=0.40)
        logging.info(f"Step 2 Complete: Detected {len(deals)} deals.")

        sent = dispatch_deal_alerts(db, deals)
        logging.info(f"Step 3 Complete: Dispatched {sent} new user alerts.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
