#!/usr/bin/env python3
"""
Restore seed_data route stats (distance_km, elevation_gain, max_elevation)
and regenerate elevation_profile from the original 5-point seed coordinates
using EU DEM 25 m (Copernicus) via opentopodata.org.

OSM geometry in path_geom is NOT touched — the map keeps real OSM tracks.

Usage (run from the backend/ directory):
    python scripts/restore_seed_stats.py
    python scripts/restore_seed_stats.py --dry-run
"""

import argparse
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from models.base import SessionLocal
from services.elevation import build_elevation_profile, fetch_elevations

_ROUTE_DELAY = 2

# ---------------------------------------------------------------------------
# Seed data: original metadata + 5-point waypoints (lat, lon)
# ---------------------------------------------------------------------------
SEED_ROUTES = [
    {
        "name": "Hoverla from Zaroslyak",
        "distance_km": 10,
        "elevation_gain": 600,
        "max_elevation": 2061,
        "summit_at_end": True,   # ascent route — summit is the last point
        "coords": [              # (lat, lon)
            (48.1394, 24.4964),
            (48.1430, 24.4972),
            (48.1480, 24.4981),
            (48.1540, 24.4993),
            (48.1594, 24.5003),
        ],
    },
    {
        "name": "Petros from Lazeshchyna",
        "distance_km": 14,
        "elevation_gain": 850,
        "max_elevation": 2020,
        "summit_at_end": True,
        "coords": [
            (48.1050, 24.4300),
            (48.1130, 24.4400),
            (48.1250, 24.4520),
            (48.1350, 24.4620),
            (48.1417, 24.4681),
        ],
    },
    {
        "name": "Chornohora Ridge Traverse (Hoverla – Pip Ivan)",
        "distance_km": 32,
        "elevation_gain": 2100,
        "max_elevation": 2061,
        "summit_at_end": False,  # traverse — Hoverla (first point) is the highest
        "coords": [
            (48.1594, 24.5003),
            (48.1480, 24.5150),
            (48.1350, 24.5280),
            (48.1200, 24.5400),
            (48.1100, 24.5580),
            (48.0980, 24.5800),
            (48.0880, 24.6000),
            (48.0783, 24.6114),
        ],
    },
    {
        "name": "Pip Ivan via Dzembronya",
        "distance_km": 16,
        "elevation_gain": 1150,
        "max_elevation": 2028,
        "summit_at_end": True,
        "coords": [
            (48.1030, 24.6800),
            (48.0970, 24.6650),
            (48.0900, 24.6480),
            (48.0850, 24.6300),
            (48.0820, 24.6200),
            (48.0783, 24.6114),
        ],
    },
    {
        "name": "Blyznytsia from Dragobrat",
        "distance_km": 9,
        "elevation_gain": 530,
        "max_elevation": 1883,
        "summit_at_end": True,
        "coords": [
            (48.2230, 24.1920),
            (48.2215, 24.1900),
            (48.2200, 24.1870),
            (48.2185, 24.1850),
            (48.2167, 24.1833),
        ],
    },
]


async def process(route: dict, dry_run: bool) -> bool:
    name = route["name"]
    coords = route["coords"]

    print(f"  fetching EU DEM for {len(coords)} seed waypoints...")
    elevations = await fetch_elevations(coords)
    if elevations is None:
        print("  ERROR — elevation API failed")
        return False

    profile = build_elevation_profile(coords, elevations)

    # Normalize km axis to match distance_km (seed coords are simplified
    # 5-point sketches — haversine distance between them differs from the
    # actual trail distance).
    actual_km = profile[-1]["km"]
    if actual_km > 0:
        scale = route["distance_km"] / actual_km
        profile = [
            {"km": round(p["km"] * scale, 2), "elevation": p["elevation"]}
            for p in profile
        ]

    # Correct peak elevation — EU DEM underreports sharp summits by up to 250 m.
    # For ascent routes the summit is always the last waypoint.
    # For traverse routes (summit_at_end=False) the highest DEM point is corrected.
    if route["summit_at_end"]:
        peak_idx = len(profile) - 1
    else:
        peak_idx = max(range(len(profile)), key=lambda i: profile[i]["elevation"])

    old_peak = profile[peak_idx]["elevation"]
    profile[peak_idx]["elevation"] = route["max_elevation"]

    print(f"  peak corrected: {old_peak} m -> {route['max_elevation']} m  "
          f"(point {peak_idx + 1}/{len(profile)})")
    print(f"  profile: {profile[0]['elevation']} m .. {profile[-1]['elevation']} m  "
          f"over {route['distance_km']} km")

    if dry_run:
        return True

    db = SessionLocal()
    try:
        db.execute(
            text("""
                UPDATE routes
                SET distance_km     = :dist,
                    elevation_gain  = :gain,
                    max_elevation   = :max_el,
                    elevation_profile = CAST(:profile AS jsonb)
                WHERE name = :name
            """),
            {
                "dist":    route["distance_km"],
                "gain":    route["elevation_gain"],
                "max_el":  route["max_elevation"],
                "profile": json.dumps(profile),
                "name":    name,
            },
        )
        db.commit()
        print("  Updated OK")
    except Exception as exc:
        db.rollback()
        print(f"  DB ERROR: {exc}")
        return False
    finally:
        db.close()

    return True


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Restore seed stats and rebuild elevation profiles from seed coordinates."
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.dry_run:
        print("DRY RUN — database will not be modified\n")

    ok = 0
    for route in SEED_ROUTES:
        print(f">> {route['name']}")
        success = await process(route, args.dry_run)
        if success:
            ok += 1
        print()
        time.sleep(_ROUTE_DELAY)

    print(f"Done. {ok}/{len(SEED_ROUTES)} routes restored.")


if __name__ == "__main__":
    asyncio.run(main())
