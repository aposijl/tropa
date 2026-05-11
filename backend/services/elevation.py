import math

import httpx

# EU DEM 25 m (Copernicus) via opentopodata.org — accurate for Ukrainian Carpathians.
# Falls back to SRTM-30m if EU DEM returns no data.
_EUDEM_URL = "https://api.opentopodata.org/v1/eudem25m"
_SRTM_URL = "https://api.opentopodata.org/v1/srtm30m"
_BATCH_SIZE = 100  # opentopodata limit per request


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


async def _fetch_opentopodata(
    client: httpx.AsyncClient,
    url: str,
    batch: list[tuple[float, float]],
) -> list[int] | None:
    """Single batch request to an opentopodata endpoint. Returns elevations or None."""
    locations = "|".join(f"{lat},{lon}" for lat, lon in batch)
    try:
        resp = await client.get(url, params={"locations": locations})
        resp.raise_for_status()
        results = resp.json().get("results", [])
        if len(results) != len(batch):
            return None
        elevations = [r.get("elevation") for r in results]
        if any(e is None for e in elevations):
            return None
        return [int(e) for e in elevations]
    except Exception:
        return None


async def fetch_elevations(coords: list[tuple[float, float]]) -> list[int] | None:
    """
    Fetch elevation (metres) for each (lat, lon) pair.
    Uses EU DEM 25 m (Copernicus) via opentopodata.org for Carpathian accuracy;
    falls back to SRTM 30 m if EU DEM fails.
    Returns a list in the same order, or None on complete failure.
    """
    if not coords:
        return []

    all_elevations: list[int] = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        for i in range(0, len(coords), _BATCH_SIZE):
            batch = coords[i : i + _BATCH_SIZE]

            result = await _fetch_opentopodata(client, _EUDEM_URL, batch)
            if result is None:
                result = await _fetch_opentopodata(client, _SRTM_URL, batch)
            if result is None:
                return None

            all_elevations.extend(result)

    return all_elevations


def build_elevation_profile(
    coords: list[tuple[float, float]],
    elevations: list[int],
) -> list[dict]:
    """Build [{km, elevation}] profile from (lat, lon) pairs and corresponding elevations."""
    profile: list[dict] = []
    cumulative_km = 0.0
    for i, (lat, lon) in enumerate(coords):
        if i > 0:
            prev_lat, prev_lon = coords[i - 1]
            cumulative_km += _haversine_km(prev_lat, prev_lon, lat, lon)
        profile.append({"km": round(cumulative_km, 2), "elevation": elevations[i]})
    return profile
