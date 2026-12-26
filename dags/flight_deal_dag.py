from datetime import datetime, timedelta
from airflow.sdk import dag, task  # type: ignore
from sqlalchemy import select
from app.database import SessionLocal
from app.models import PriceSnapshot, WatchedRoute
from app.services.deal_detector import find_recent_deals
from app.services.flight_provider import FlightProvider
from app.services.notifier import dispatch_deal_alerts

@dag(
    dag_id="flight_deal_pipeline",
    schedule="0 */4 * * *",  # Every 4 hours
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,  # Prevents overlapping runs automatically
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["flights", "production"],
)
def flight_deal_pipeline():

    @task
    def get_active_routes() -> list[dict]:
        db = SessionLocal()
        try:
            routes = db.scalars(select(WatchedRoute).where(WatchedRoute.is_active.is_(True))).all()
            return [
                {"id": r.id, "origin": r.origin, "destination": r.destination, "baseline": r.baseline_avg_price or 800.0}
                for r in routes
            ]
        finally:
            db.close()

    @task(pool="flight_api_pool")
    def scrape_single_route(route_data: dict) -> int:
        provider = FlightProvider()
        offers = provider.fetch_offers(route_data["origin"], route_data["destination"], route_data["baseline"])

        db = SessionLocal()
        try:
            snapshots = [
                PriceSnapshot(
                    route_id=route_data["id"],
                    price=o.price,
                    airline=o.airline,
                    departure_date=o.departure_date,
                )
                for o in offers
            ]
            db.add_all(snapshots)
            db.commit()
            return len(snapshots)
        finally:
            db.close()

    @task
    def detect_and_notify(scraped_counts: list[int]) -> int:
        db = SessionLocal()
        try:
            deals = find_recent_deals(db, lookback_hours=6, min_discount=0.40)
            return dispatch_deal_alerts(db, deals)
        finally:
            db.close()

    routes = get_active_routes()
    counts = scrape_single_route.expand(route_data=routes)
    detect_and_notify(counts)

flight_deal_pipeline()