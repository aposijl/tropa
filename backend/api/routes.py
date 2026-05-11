import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from api.deps import get_current_user
from models.base import get_db
from models.route import Route
from models.user import User, UserProfile
from schemas import RecommendRequest, RouteRecommendation, RouteResponse
from services.safety import calculate_safety_index
from services.scoring import calculate_route_score
from services.weather import get_weather_for_date

router = APIRouter()

# Fallback coords if route has no geometry
_REGION_COORDS: dict[str, tuple[float, float]] = {
    "Chornohora":             (48.15, 24.50),
    "Svydovets":              (48.22, 24.18),
    "Gorgany":                (48.55, 23.90),
    "Borzhava":               (48.45, 23.15),
    "Polonyny":               (48.45, 22.80),
    "Marmarosy":              (47.95, 24.25),
    "Chyvchyny":              (47.80, 24.90),
    "Pokuttia-Bukovyna":      (48.20, 25.30),
    "Skolivski Beskydy":      (49.05, 23.60),
    "Stryi-Syansky Beskydy":  (49.10, 22.70),
    "Carpathians":            (48.40, 24.00),
}
_DEFAULT_COORDS = (48.40, 24.00)


def _route_weather_coords(route: Route) -> tuple[float, float]:
    """
    Return (lat, lon) for weather lookup — the route's centroid if geometry
    is available, otherwise the region center.
    Rounded to 1 decimal (~11 km) so nearby routes share the same API call.
    """
    if route.coordinates:
        lats = [c[0] for c in route.coordinates]
        lons = [c[1] for c in route.coordinates]
        return round(sum(lats) / len(lats), 1), round(sum(lons) / len(lons), 1)
    region_name = route.region.name if route.region else None
    return _REGION_COORDS.get(region_name, _DEFAULT_COORDS)


@router.get("/", response_model=list[RouteResponse])
def list_routes(db: Session = Depends(get_db)):
    routes = db.query(Route).options(joinedload(Route.region)).order_by(Route.name).all()
    return [RouteResponse.model_validate(r) for r in routes]


@router.get("/{route_id}", response_model=RouteResponse)
def get_route(route_id: UUID, db: Session = Depends(get_db)):
    route = db.query(Route).options(joinedload(Route.region)).filter(Route.id == route_id).first()
    if not route:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Route not found.")
    return RouteResponse.model_validate(route)


@router.get("/{route_id}/safety", response_model=RouteRecommendation)
async def route_safety(
    route_id: UUID,
    date: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Please fill in your profile before requesting safety analysis.",
        )

    from datetime import date as date_type
    route = db.query(Route).options(joinedload(Route.region)).filter(Route.id == route_id).first()
    if not route:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Route not found.")

    planned_date = date_type.fromisoformat(date)
    lat, lon = _route_weather_coords(route)
    weather = await get_weather_for_date(lat, lon, planned_date)

    score, breakdown = calculate_route_score(route, profile, planned_date)
    safety = calculate_safety_index(route, profile, weather, planned_date)
    final = round(score * 0.6 + (1 - safety["score"] / 100) * 0.4, 2)

    return RouteRecommendation(
        **RouteResponse.model_validate(route).model_dump(),
        score=final,
        safety_level=safety["level"],
        safety_score=safety["score"],
        risks=safety["risks"],
        score_breakdown=breakdown,
        weather=weather,
    )


@router.post("/recommend", response_model=list[RouteRecommendation])
async def recommend_routes(
    body: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Please fill in your profile before requesting recommendations.",
        )

    routes = db.query(Route).options(joinedload(Route.region)).all()

    # Use region-center coords for recommendations — limits to ~6 unique weather calls
    def _region_coords(route: Route) -> tuple[float, float]:
        name = route.region.name if route.region else None
        return _REGION_COORDS.get(name, _DEFAULT_COORDS)

    coord_set = {_region_coords(r) for r in routes}
    weather_results = await asyncio.gather(
        *[get_weather_for_date(lat, lon, body.planned_date) for lat, lon in coord_set]
    )
    weather_map: dict[tuple[float, float], dict] = dict(zip(coord_set, weather_results))

    _level_order = {"SAFE": 0, "CAUTION": 1, "DANGEROUS": 2}
    recommendations: list[RouteRecommendation] = []
    for route in routes:
        weather = weather_map[_region_coords(route)]

        score, breakdown = calculate_route_score(route, profile, body.planned_date)
        safety = calculate_safety_index(route, profile, weather, body.planned_date)
        final = round(score * 0.6 + (1 - safety["score"] / 100) * 0.4, 2)

        recommendations.append(
            RouteRecommendation(
                **RouteResponse.model_validate(route).model_dump(),
                score=final,
                safety_level=safety["level"],
                safety_score=safety["score"],
                risks=safety["risks"],
                score_breakdown=breakdown,
            )
        )

    recommendations.sort(key=lambda r: (_level_order[r.safety_level], -r.score))
    return recommendations[:5]
