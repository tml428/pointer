import logging
import resend
from typing import List
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import AlertSent, User
from app.services.deal_detector import DetectedDeal
from app.services.redis_client import claim_deal_alert, get_redis_client
from app.config import settings


logger = logging.getLogger(__name__)

def _send_email_provider(to_email: str, subject: str, body: str) -> None:
    resend.api_key = settings.RESEND_API_KEY
    resend.Emails.send({
        "from": settings.EMAIL_FROM,
        "to": [to_email],
        "subject": subject,
        "text": body,
    })

def dispatch_deal_alerts(db: Session, deals: List[DetectedDeal]) -> int:
    if not deals:
        logger.info("No deals met the discount threshold this run.")
        return 0

    redis_client = get_redis_client()
    alerts_sent_count = 0

    for deal in deals:
        origin = deal.route.origin
        dest = deal.route.destination

        # Query PostgreSQL ARRAY column: find users whose home_airports contains `origin`
        matching_users = db.scalars(
            select(User).where(User.home_airports.any(origin))
        ).all()

        for user in matching_users:
            # 1. Atomic Redis deduplication check (prevents duplicate emails for 7 days)
            if not claim_deal_alert(redis_client, user.id, origin, dest, ttl_days=7):
                logger.info(f"Skipping duplicate alert for {user.email} on {origin}->{dest} (Redis cooldown active).")
                continue

            # 2. Format and send email
            subject = f"[{deal.deal_tier}] {origin} to {dest} for ${deal.snapshot.price:.0f} ({deal.discount_pct}% off!)"
            body = (
                f"Flight Deal Alert!\n"
                f"Route: {origin} -> {dest}\n"
                f"Price: ${deal.snapshot.price:.2f} (Usually ~${deal.route.baseline_avg_price:.2f})\n"
                f"Airline: {deal.snapshot.airline}\n"
                f"Sample Departure: {deal.snapshot.departure_date.strftime('%Y-%m-%d')}\n"
            )
            _send_email_provider(user.email, subject, body)

            # 3. Record permanent audit log in Neon Postgres
            audit_record = AlertSent(
                user_id=user.id,
                snapshot_id=deal.snapshot.id,
            )
            db.add(audit_record)
            alerts_sent_count += 1

    if alerts_sent_count > 0:
        db.commit()

    return alerts_sent_count
