import random
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


@dataclass
class FlightOffer:
    origin: str
    destination: str
    price: float
    airline: str
    departure_date: datetime


class TransientAPIError(Exception):
    """Raised when an external flight API hits a rate limit or temporary outage."""
    pass


class FlightProvider:
    AIRLINES = ["Delta", "United", "ANA", "British Airways", "JetBlue", "Virgin Atlantic"]

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=16),
        retry=retry_if_exception_type(TransientAPIError),
        reraise=True,
    )
    def fetch_offers(self, origin: str, destination: str, baseline_price: float) -> List[FlightOffer]:
        """
        Fetches flight offers for a route.
        Currently uses a realistic simulator (with 10% simulated API flakiness to test retries
        and 25% chance of a flight deal drop). Swap this body for Amadeus API calls later.
        """
        # Simulate network latency & rate-limit pacing
        time.sleep(0.3)

        # Simulate occasional 429/503 API error so you can watch tenacity retry in logs
        if random.random() < 0.10:
            raise TransientAPIError(f"Simulated 429 Rate Limit fetching {origin}->{destination}")

        offers: List[FlightOffer] = []
        now = datetime.now(timezone.utc)

        # Check 3 upcoming travel windows (30, 60, and 90 days out)
        for days_out in (30, 60, 90):
            dep_date = now + timedelta(days=days_out)

            # 25% chance of generating a steep deal (45% to 75% off baseline)
            if random.random() < 0.25:
                discount_factor = random.uniform(0.25, 0.55)
            else:
                # Normal market fluctuation (-10% to +20% around baseline)
                discount_factor = random.uniform(0.90, 1.20)

            price = round(baseline_price * discount_factor, 2)
            offers.append(
                FlightOffer(
                    origin=origin,
                    destination=destination,
                    price=price,
                    airline=random.choice(self.AIRLINES),
                    departure_date=dep_date,
                )
            )

        return offers
