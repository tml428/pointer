from app.database import SessionLocal
from app.models import User, WatchedRoute

def seed():
    db = SessionLocal()
    try:
        user = User(email="traveler@example.com", home_airports=["JFK", "LGA"], is_premium=True)
        route1 = WatchedRoute(origin="JFK", destination="NRT", baseline_avg_price=1150.00)
        route2 = WatchedRoute(origin="JFK", destination="LHR", baseline_avg_price=680.00)
        db.add_all([user, route1, route2])
        db.commit()
        print("Neon dev branch seeded successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
