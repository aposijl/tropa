#!/usr/bin/env python3
"""
Import a GPX file into the Tropa database — updates path_geom and distance_km
for a route found by name.

Usage (run from the backend/ directory):
    python scripts/import_gpx.py path/to/file.gpx "Route Name"
    python scripts/import_gpx.py path/to/file.gpx "Route Name" --dry-run
"""

import argparse
import math
import os
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from geoalchemy2.elements import WKTElement
from sqlalchemy import text

from models.base import SessionLocal, engine
from models.route import Region, Route

# GPX namespace used in <gpx xmlns="..."> declarations
_GPX_NS = "http://www.topografix.com/GPX/1/1"


def parse_gpx(path: str) -> tuple[list[tuple[float, float]], list[float | None]]:
    """
    Parse all trackpoints from a GPX file.
    Returns:
      coords    — (lon, lat) tuples in PostGIS/WKT order
      elevations — elevation in metres per point, or None if <ele> is absent
    """
    tree = ET.parse(path)
    root = tree.getroot()

    ns = _GPX_NS if root.tag.startswith("{") else ""
    prefix = f"{{{ns}}}" if ns else ""

    coords: list[tuple[float, float]] = []
    elevations: list[float | None] = []
    for trkpt in root.iter(f"{prefix}trkpt"):
        lat = trkpt.get("lat")
        lon = trkpt.get("lon")
        if lat is None or lon is None:
            continue
        coords.append((float(lon), float(lat)))
        ele_el = trkpt.find(f"{prefix}ele")
        elevations.append(float(ele_el.text) if ele_el is not None else None)

    return coords, elevations


def build_elevation_profile(
    coords: list[tuple[float, float]],
    elevations: list[float | None],
) -> list[dict] | None:
    """Build [{km, elevation}] from GPX coords+elevations. Returns None if no ele data."""
    if not any(e is not None for e in elevations):
        return None

    profile = []
    cum_km = 0.0
    for i, ((lon, lat), ele) in enumerate(zip(coords, elevations)):
        if i > 0:
            lon0, lat0 = coords[i - 1]
            cum_km += _haversine_km(lat0, lon0, lat, lon)
        if ele is not None:
            profile.append({"km": round(cum_km, 2), "elevation": int(ele)})

    return profile if profile else None


def to_wkt(coords_lon_lat: list[tuple[float, float]]) -> str:
    pts = ", ".join(f"{lon:.6f} {lat:.6f}" for lon, lat in coords_lon_lat)
    return f"LINESTRING({pts})"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


def calculate_total_km(coords_lon_lat: list[tuple[float, float]]) -> float:
    total = 0.0
    for i in range(1, len(coords_lon_lat)):
        lon1, lat1 = coords_lon_lat[i - 1]
        lon2, lat2 = coords_lon_lat[i]
        total += _haversine_km(lat1, lon1, lat2, lon2)
    return total


def update_db(
    route_name: str,
    wkt: str,
    coords: list[tuple[float, float]],
    profile: list[dict] | None,
) -> bool:
    total_km = calculate_total_km(coords)
    distance_km = max(1, round(total_km))

    db = SessionLocal()
    try:
        route = db.query(Route).filter_by(name=route_name).first()
        if not route:
            print(f"Route not found in DB: {route_name!r}")
            return False

        route.path_geom = WKTElement(wkt, srid=4326)
        route.distance_km = distance_km
        if profile:
            route.elevation_profile = profile

        db.commit()
        print(f"distance_km: {distance_km} km  (raw {total_km:.2f} km)")
        return True
    except Exception as exc:
        db.rollback()
        print(f"DB ERROR: {exc}")
        return False
    finally:
        db.close()


def create_and_import(
    route_name: str,
    wkt: str,
    coords: list[tuple[float, float]],
    profile: list[dict] | None,
    region_name: str,
    elevation_gain: int,
    max_elevation: int,
    difficulty: int,
    duration_days: int,
) -> bool:
    total_km = calculate_total_km(coords)
    distance_km = max(1, round(total_km))

    db = SessionLocal()
    try:
        # Get or create region via ORM (so uuid4 default is applied)
        region = db.query(Region).filter_by(name=region_name).first()
        if region:
            print(f"Region found: {region_name!r}")
        else:
            region = Region(name=region_name, country="Ukraine")
            db.add(region)
            db.flush()
            print(f"Region created: {region_name!r}")

        # Get or create route
        route = db.query(Route).filter_by(name=route_name).first()
        if route:
            print(f"Route already exists, updating geometry and profile.")
            route.path_geom = WKTElement(wkt, srid=4326)
            route.distance_km = distance_km
            if profile:
                route.elevation_profile = profile
        else:
            route = Route(
                name=route_name,
                distance_km=distance_km,
                elevation_gain=elevation_gain,
                max_elevation=max_elevation,
                difficulty=difficulty,
                duration_days=duration_days,
                required_equipment=["trekking poles", "rain jacket", "warm layer", "water"],
                path_geom=WKTElement(wkt, srid=4326),
                elevation_profile=profile,
                region_id=region.id,
            )
            db.add(route)
            print(f"Route created: {route_name!r}")

        db.commit()
        print(f"distance_km: {distance_km} km  (raw {total_km:.2f} km)")
        return True
    except Exception as exc:
        db.rollback()
        print(f"DB ERROR: {exc}")
        return False
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import a GPX track into the Tropa database."
    )
    parser.add_argument("gpx_file", help="Path to the .gpx file")
    parser.add_argument("route_name", help="Exact route name as stored in the DB")
    parser.add_argument("--dry-run", action="store_true",
                        help="Parse GPX but do not write to the database.")
    parser.add_argument("--create", action="store_true",
                        help="Create the route in the DB if it does not exist.")
    parser.add_argument("--region", default="Gorgany",
                        help="Region name (used with --create). Default: Gorgany")
    parser.add_argument("--elevation-gain", type=int, default=0,
                        help="Elevation gain in metres (used with --create).")
    parser.add_argument("--max-elevation", type=int, default=0,
                        help="Max elevation in metres (used with --create).")
    parser.add_argument("--difficulty", type=int, default=3, choices=range(1, 6),
                        help="Difficulty 1-5 (used with --create). Default: 3")
    parser.add_argument("--duration-days", type=int, default=1,
                        help="Duration in days (used with --create). Default: 1")
    args = parser.parse_args()

    if not os.path.isfile(args.gpx_file):
        print(f"File not found: {args.gpx_file}")
        sys.exit(1)

    print(f"Parsing: {args.gpx_file}")
    coords, elevations = parse_gpx(args.gpx_file)

    if not coords:
        print("No trackpoints found in GPX file.")
        sys.exit(1)

    print(f"Trackpoints parsed: {len(coords)}")

    wkt = to_wkt(coords)
    total_km = calculate_total_km(coords)
    print(f"Total distance: {total_km:.2f} km -> {max(1, round(total_km))} km")

    profile = build_elevation_profile(coords, elevations)
    if profile:
        print(f"Elevation profile: {len(profile)} points, "
              f"{profile[0]['elevation']}m -> {max(p['elevation'] for p in profile)}m")
    else:
        print("No elevation data in GPX file.")

    if args.dry_run:
        print("DRY RUN — skipping database write.")
        return

    if args.create:
        ok = create_and_import(
            route_name=args.route_name,
            wkt=wkt,
            coords=coords,
            profile=profile,
            region_name=args.region,
            elevation_gain=args.elevation_gain,
            max_elevation=args.max_elevation,
            difficulty=args.difficulty,
            duration_days=args.duration_days,
        )
    else:
        ok = update_db(args.route_name, wkt, coords, profile)

    print("Updated OK" if ok else "FAILED")


if __name__ == "__main__":
    main()
