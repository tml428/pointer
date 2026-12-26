import logging
import sys
from app.database import SessionLocal
from app.services.ingestion import ingest_all_active_routes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

def main():
    db = SessionLocal()
    try:
        count = ingest_all_active_routes(db)
        logging.info(f"Ingestion run complete. Total snapshots saved: {count}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
