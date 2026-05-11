from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from api.deps import get_current_user
from models.base import get_db
from models.plan import HikingPlan
from models.route import Route
from models.user import User, UserProfile
from schemas import PlanCreate, PlanNotesUpdate, PlanResponse, PlanStatusUpdate
from services.safety import calculate_safety_index
from services.weather import get_weather_for_date

router = APIRouter()

_REGION_COORDS: dict[str, tuple[float, float]] = {
    "Chornohora": (48.15, 24.50),
    "Svydovets":  (48.22, 24.18),
}
_DEFAULT_COORDS = (48.15, 24.50)


@router.get("/", response_model=list[PlanResponse])
def list_plans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(HikingPlan)
        .filter(HikingPlan.user_id == current_user.id)
        .order_by(HikingPlan.planned_date)
        .all()
    )


@router.post("/", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
async def create_plan(
    body: PlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    route = (
        db.query(Route)
        .options(joinedload(Route.region))
        .filter(Route.id == body.route_id)
        .first()
    )
    if not route:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Route not found.")

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Please fill in your profile before creating a plan.",
        )

    region_name = route.region.name if route.region else None
    lat, lon = _REGION_COORDS.get(region_name, _DEFAULT_COORDS)
    weather = await get_weather_for_date(lat, lon, body.planned_date)

    safety = calculate_safety_index(route, profile, weather, body.planned_date)

    plan = HikingPlan(
        user_id=current_user.id,
        route_id=route.id,
        planned_date=body.planned_date,
        notes=body.notes,
        safety_report={
            "level": safety["level"],
            "score": safety["score"],
            "risks": safety["risks"],
            "weather": weather,
        },
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(HikingPlan).filter(
        HikingPlan.id == plan_id,
        HikingPlan.user_id == current_user.id,
    ).first()
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    db.delete(plan)
    db.commit()


@router.post("/{plan_id}/recalculate", response_model=PlanResponse)
async def recalculate_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(HikingPlan).filter(
        HikingPlan.id == plan_id,
        HikingPlan.user_id == current_user.id,
    ).first()
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Plan not found.")

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Profile not found.")

    route = (
        db.query(Route)
        .options(joinedload(Route.region))
        .filter(Route.id == plan.route_id)
        .first()
    )
    if not route:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Route not found.")

    region_name = route.region.name if route.region else None
    lat, lon = _REGION_COORDS.get(region_name, _DEFAULT_COORDS)
    weather = await get_weather_for_date(lat, lon, plan.planned_date)

    safety = calculate_safety_index(route, profile, weather, plan.planned_date)
    plan.safety_report = {
        "level":   safety["level"],
        "score":   safety["score"],
        "risks":   safety["risks"],
        "weather": weather,
    }
    db.commit()
    db.refresh(plan)
    return plan


@router.patch("/{plan_id}/notes", response_model=PlanResponse)
def update_plan_notes(
    plan_id: str,
    body: PlanNotesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(HikingPlan).filter(
        HikingPlan.id == plan_id,
        HikingPlan.user_id == current_user.id,
    ).first()
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    plan.notes = body.notes
    db.commit()
    db.refresh(plan)
    return plan


@router.patch("/{plan_id}/status", response_model=PlanResponse)
def update_plan_status(
    plan_id: str,
    body: PlanStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(HikingPlan).filter(
        HikingPlan.id == plan_id,
        HikingPlan.user_id == current_user.id,
    ).first()
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    plan.status = body.status
    db.commit()
    db.refresh(plan)
    return plan
