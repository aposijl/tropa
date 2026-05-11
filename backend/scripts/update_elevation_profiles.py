#!/usr/bin/env python3
"""
Fetch real elevation data from Open-Elevation API and update elevation_profile
for all routes in the Tropa database.

Usage (run from the backend/ directory so .env is found):
    python scripts/update_elevation_profiles.py
    python scripts/update_elevation_profiles.py --dry-run
"""

import argparse
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from geoalchemy2.shape import to_shape
from sqlalchemy import text

from models.base import SessionLocal
from models.route import Route
from services.elevation import build_elevation_profile, fetch_elevations

# Seconds to wait between routes — Open-Elevation is a free community service
_ROUTE_DELAY = 2


def _subsample(coords: list[tuple[float, float]], n: int = 20) -> list[tuple[float, float]]:
    """Return up to n evenly-spaced points from coords."""
    if len(coords) <= n:
        return coords
    step = (len(coords) - 1) / (n - 1)
    return [coords[round(i * step)] for i in range(n)]


async def process_route(route: Route, dry_run: bool) -> bool:
    if route.path_geom is None:
        print("  SKIP — no geometry in DB (run import_osm_routes.py first)")
        return False

    try:
        shape = to_shape(route.path_geom)
        # path_geom stores (lon, lat) — convert to (lat, lon) for Open-Elevation
        coords = [(lat, lon) for lon, lat in shape.coords]
    except Exception as exc:
        print(f"  ERROR parsing geometry: {exc}")
        return False

    sampled = _subsample(coords, n=20)
    print(f"  {len(coords)} coordinate pts -> sampling {len(sampled)}")

    elevations = await fetch_elevations(sampled)
    if elevations is None:
        print("  ERROR — Open-Elevation API request failed")
        return False

    profile = build_elevation_profile(sampled, elevations)

    # Correct the peak elevation: DEM rasters underreport sharp summits by up to 250 m.
    # We find the highest sampled point and replace its elevation with the verified
    # max_elevation stored in the DB (set from authoritative sources in seed_data).
    if route.max_elevation:
        peak_idx = max(range(len(profile)), key=lambda i: profile[i]["elevation"])
        old_peak = profile[peak_idx]["elevation"]
        profile[peak_idx]["elevation"] = route.max_elevation
        print(f"  peak corrected: {old_peak} m -> {route.max_elevation} m")

    # Cumulative elevation gain = sum of all positive step-to-step differences.
    elevation_gain = int(sum(
        max(0, profile[i]["elevation"] - profile[i - 1]["elevation"])
        for i in range(1, len(profile))
    ))

    total_km = round(profile[-1]["km"], 1)
    print(f"  profile: {total_km} km, gain {elevation_gain} m, "
          f"{profile[0]['elevation']}-{profile[-1]['elevation']} m")

    if dry_run:
        return True

    db = SessionLocal()
    try:
        db.execute(
            text(
                "UPDATE routes "
                "SET elevation_profile = CAST(:p AS jsonb), "
                "    elevation_gain = :gain "
                "WHERE id = :id"
            ),
            {"p": json.dumps(profile), "gain": elevation_gain, "id": str(route.id)},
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
        description="Update elevation_profile for all routes using Open-Elevation API."
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Fetch elevations but do not write to the database.",
    )
    args = parser.parse_args()

    if args.dry_run:
        print("DRY RUN — database will not be modified\n")

    db = SessionLocal()
    try:
        routes = db.query(Route).order_by(Route.name).all()
    finally:
        db.close()

    ok = 0
    for route in routes:
        print(f">> {route.name}")
        success = await process_route(route, args.dry_run)
        if success:
            ok += 1
        print()
        time.sleep(_ROUTE_DELAY)

    print(f"Done. {ok}/{len(routes)} routes updated.")


if __name__ == "__main__":
    asyncio.run(main())
