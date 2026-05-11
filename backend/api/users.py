from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.deps import get_current_user
from models.base import get_db
from models.user import User, UserProfile
from schemas import UserProfileResponse, UserProfileUpdate

router = APIRouter()


@router.get("/profile", response_model=UserProfileResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    if not current_user.profile:
        return UserProfileResponse(
            user_id=current_user.id,
            fitness_level=1,
            experience_hikes=0,
            max_distance_km=10,
            max_elevation_gain=500,
            age=None,
            equipment=[],
        )
    return current_user.profile


@router.put("/profile", response_model=UserProfileResponse)
def upsert_profile(
    body: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if profile is None:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    profile.fitness_level = body.fitness_level
    profile.experience_hikes = body.experience_hikes
    profile.max_distance_km = body.max_distance_km
    profile.max_elevation_gain = body.max_elevation_gain
    profile.age = body.age
    profile.equipment = body.equipment
    profile.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(profile)
    return profile
