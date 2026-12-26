from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.models import PriceSnapshot, WatchedRoute

@dataclass
class DetectedDeal:
    snapshot: PriceSnapshot
    route: WatchedRoute
    discount_pct: float
    deal_tier: str  # "MISTAKE_FARE" or "GREAT_DEAL"

def find_recent_deals(db: Session, lookback_hours: int = 6, min_discount: float = 0.40) -> List[DetectedDeal]:
    """
    Finds the lowest-priced recent snapshot per route that meets or exceeds `min_discount` (e.g., 40% off).
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)

    stmt = (
        select(PriceSnapshot)
        .options(joinedload(PriceSnapshot.route))
        .where(PriceSnapshot.scraped_at >= cutoff)
        .order_by(PriceSnapshot.price.asc())
    )
    snapshots = db.scalars(stmt).all()

    # Keep only the single cheapest snapshot per route in this window so we don't evaluate 3 dates separately
    best_per_route: dict[int, PriceSnapshot] = {}
    for snap in snapshots:
        if snap.route_id not in best_per_route:
            best_per_route[snap.route_id] = snap

    deals: List[DetectedDeal] = []
    for route_id, snap in best_per_route.items():
        baseline = snap.route.baseline_avg_price
        if not baseline or baseline <= 0:
            continue

        discount_pct = (baseline - snap.price) / baseline
        if discount_pct >= min_discount:
            tier = "MISTAKE_FARE" if discount_pct >= 0.70 else "GREAT_DEAL"
            deals.append(
                DetectedDeal(
                    snapshot=snap,
                    route=snap.route,
                    discount_pct=round(discount_pct * 100, 1),
                    deal_tier=tier,
                )
            )

    return deals
