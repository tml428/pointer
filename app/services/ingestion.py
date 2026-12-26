import logging
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import PriceSnapshot, WatchedRoute
from app.services.flight_provider import FlightProvider

logger = logging.getLogger(__name__)


def ingest_all_active_routes(db: Session) -> int:
    provider = FlightProvider()

    # Fetch only active routes
    routes = db.scalars(select(WatchedRoute).where(WatchedRoute.is_active.is_(True))).all()
    if not routes:
        logger.warning("No active watched routes found in database.")
        return 0

    new_snapshots: list[PriceSnapshot] = []

    for route in routes:
        baseline = route.baseline_avg_price or 800.00
        try:
            logger.info(f"Fetching offers for {route.origin} -> {route.destination}...")
            offers = provider.fetch_offers(route.origin, route.destination, baseline)

            for offer in offers:
                new_snapshots.append(
                    PriceSnapshot(
                        route_id=route.id,
                        price=offer.price,
                        airline=offer.airline,
                        departure_date=offer.departure_date,
                    )
                )
        except Exception as exc:
            # Isolate failures per route so one bad airport code doesn't crash the entire batch
            logger.error(f"Failed to ingest {route.origin}->{route.destination} after retries: {exc}")

    if new_snapshots:
        db.add_all(new_snapshots)
        db.commit()
        logger.info(f"Successfully inserted {len(new_snapshots)} price snapshots into Neon.")

    return len(new_snapshots)
