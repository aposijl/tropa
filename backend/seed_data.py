import sys
from datetime import datetime, timezone

import bcrypt
from geoalchemy2.elements import WKTElement

from models.base import SessionLocal
from models.plan import HikingPlan  # noqa: F401
from models.route import Region, Route
from models.user import User, UserProfile


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def seed():
    db = SessionLocal()
    try:
        if db.query(Region).count() > 0:
            print("Database already seeded. Skipping.")
            return

        # ------------------------------------------------------------------
        # Regions
        # ------------------------------------------------------------------
        chornohora = Region(name="Chornohora", country="Ukraine")
        svydovets = Region(name="Svydovets", country="Ukraine")
        db.add_all([chornohora, svydovets])
        db.flush()

        # ------------------------------------------------------------------
        # Routes
        # WKT uses (longitude latitude) order
        # ------------------------------------------------------------------
        routes = [
            Route(
                name="Hoverla from Zaroslyak",
                distance_km=10,
                elevation_gain=600,
                max_elevation=2061,
                difficulty=3,
                duration_days=1,
                required_equipment=["trekking poles", "rain jacket", "warm layer", "water"],
                path_geom=WKTElement(
                    "LINESTRING("
                    "24.4964 48.1394,"
                    "24.4972 48.1430,"
                    "24.4981 48.1480,"
                    "24.4993 48.1540,"
                    "24.5003 48.1594"
                    ")",
                    srid=4326,
                ),
                elevation_profile=[
                    {"km": 0, "elevation": 1460},
                    {"km": 2, "elevation": 1650},
                    {"km": 4, "elevation": 1850},
                    {"km": 7, "elevation": 1980},
                    {"km": 10, "elevation": 2061},
                ],
                region_id=chornohora.id,
            ),
            Route(
                name="Petros from Lazeshchyna",
                distance_km=14,
                elevation_gain=850,
                max_elevation=2020,
                difficulty=3,
                duration_days=1,
                required_equipment=["trekking poles", "rain jacket", "warm layer", "water", "navigation"],
                path_geom=WKTElement(
                    "LINESTRING("
                    "24.4300 48.1050,"
                    "24.4400 48.1130,"
                    "24.4520 48.1250,"
                    "24.4620 48.1350,"
                    "24.4681 48.1417"
                    ")",
                    srid=4326,
                ),
                elevation_profile=[
                    {"km": 0, "elevation": 1170},
                    {"km": 3, "elevation": 1400},
                    {"km": 6, "elevation": 1650},
                    {"km": 10, "elevation": 1850},
                    {"km": 14, "elevation": 2020},
                ],
                region_id=chornohora.id,
            ),
            Route(
                name="Chornohora Ridge Traverse (Hoverla – Pip Ivan)",
                distance_km=32,
                elevation_gain=2100,
                max_elevation=2061,
                difficulty=5,
                duration_days=3,
                required_equipment=[
                    "tent", "sleeping bag", "trekking poles", "rain jacket",
                    "warm layer", "navigation", "first aid kit", "water filter",
                ],
                winter_equipment=["crampons"],
                path_geom=WKTElement(
                    "LINESTRING("
                    "24.5003 48.1594,"
                    "24.5150 48.1480,"
                    "24.5280 48.1350,"
                    "24.5400 48.1200,"
                    "24.5580 48.1100,"
                    "24.5800 48.0980,"
                    "24.6000 48.0880,"
                    "24.6114 48.0783"
                    ")",
                    srid=4326,
                ),
                elevation_profile=[
                    {"km": 0, "elevation": 2061},
                    {"km": 5, "elevation": 1850},
                    {"km": 10, "elevation": 2035},
                    {"km": 16, "elevation": 1780},
                    {"km": 22, "elevation": 1998},
                    {"km": 28, "elevation": 1900},
                    {"km": 32, "elevation": 2028},
                ],
                region_id=chornohora.id,
            ),
            Route(
                name="Pip Ivan via Dzembronya",
                distance_km=16,
                elevation_gain=1150,
                max_elevation=2028,
                difficulty=4,
                duration_days=2,
                required_equipment=[
                    "tent", "sleeping bag", "trekking poles", "rain jacket",
                    "warm layer", "navigation", "first aid kit",
                ],
                path_geom=WKTElement(
                    "LINESTRING("
                    "24.6800 48.1030,"
                    "24.6650 48.0970,"
                    "24.6480 48.0900,"
                    "24.6300 48.0850,"
                    "24.6200 48.0820,"
                    "24.6114 48.0783"
                    ")",
                    srid=4326,
                ),
                elevation_profile=[
                    {"km": 0, "elevation": 880},
                    {"km": 4, "elevation": 1200},
                    {"km": 8, "elevation": 1550},
                    {"km": 12, "elevation": 1800},
                    {"km": 16, "elevation": 2028},
                ],
                region_id=chornohora.id,
            ),
            Route(
                name="Blyznytsia from Dragobrat",
                distance_km=9,
                elevation_gain=530,
                max_elevation=1883,
                difficulty=2,
                duration_days=1,
                required_equipment=["trekking poles", "rain jacket", "warm layer", "water"],
                path_geom=WKTElement(
                    "LINESTRING("
                    "24.1920 48.2230,"
                    "24.1900 48.2215,"
                    "24.1870 48.2200,"
                    "24.1850 48.2185,"
                    "24.1833 48.2167"
                    ")",
                    srid=4326,
                ),
                elevation_profile=[
                    {"km": 0, "elevation": 1360},
                    {"km": 2, "elevation": 1500},
                    {"km": 5, "elevation": 1680},
                    {"km": 7, "elevation": 1800},
                    {"km": 9, "elevation": 1883},
                ],
                region_id=svydovets.id,
            ),
        ]
        db.add_all(routes)
        db.flush()

        # ------------------------------------------------------------------
        # Users
        # ------------------------------------------------------------------
        beginner = User(
            email="olena.kovalenko@example.com",
            password_hash=hash_password("password123"),
            created_at=datetime.now(timezone.utc),
        )
        expert = User(
            email="mykhailo.savchuk@example.com",
            password_hash=hash_password("password456"),
            created_at=datetime.now(timezone.utc),
        )
        db.add_all([beginner, expert])
        db.flush()

        # ------------------------------------------------------------------
        # User profiles
        # ------------------------------------------------------------------
        db.add(UserProfile(
            user_id=beginner.id,
            fitness_level=1,
            experience_hikes=3,
            max_distance_km=12,
            max_elevation_gain=400,
            age=24,
            equipment=["rain jacket", "trekking poles", "water"],
        ))
        db.add(UserProfile(
            user_id=expert.id,
            fitness_level=5,
            experience_hikes=60,
            max_distance_km=40,
            max_elevation_gain=2200,
            age=35,
            equipment=[
                "tent", "sleeping bag", "crampons", "ice axe",
                "trekking poles", "rain jacket", "warm layer",
                "navigation", "first aid kit", "water filter",
            ],
        ))

        db.commit()
        print("Seed data inserted successfully.")
        print(f"  Regions : 2 (Chornohora, Svydovets)")
        print(f"  Routes  : {len(routes)}")
        print(f"  Users   : 2 (beginner + expert)")

    except Exception as exc:
        db.rollback()
        print(f"Seed failed: {exc}", file=sys.stderr)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
