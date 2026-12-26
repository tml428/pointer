from datetime import datetime, timedelta, timezone
from airflow.sdk import dag, task  # type: ignore
from sqlalchemy import func, select
from app.database import SessionLocal
from app.models import PriceSnapshot, WatchedRoute

@dag(
    dag_id="weekly_baseline_recalculation",
    schedule="0 2 * * 0",  # Sundays at 2:00 AM
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["flights", "analytics"],
)
def weekly_baseline_recalculation():

    @task
    def recalculate_60d_baselines() -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(days=60)
        db = SessionLocal()
        try:
            routes = db.scalars(select(WatchedRoute)).all()
            updated = 0
            for route in routes:
                avg_price = db.scalar(
                    select(func.avg(PriceSnapshot.price)).where(
                        PriceSnapshot.route_id == route.id,
                        PriceSnapshot.scraped_at >= cutoff,
                    )
                )
                if avg_price:
                    route.baseline_avg_price = round(float(avg_price), 2)
                    updated += 1
            db.commit()
            return updated
        finally:
            db.close()

    recalculate_60d_baselines()

weekly_baseline_recalculation()
