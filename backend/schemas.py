from datetime import date
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Shared config — ORM models can be converted directly via model_validate()
# ---------------------------------------------------------------------------

class _OrmBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------------------
# User profile
# ---------------------------------------------------------------------------

class UserProfileUpdate(BaseModel):
    fitness_level: int = Field(ge=1, le=5)
    experience_hikes: int = Field(ge=0)
    max_distance_km: int = Field(ge=1)
    max_elevation_gain: int = Field(ge=0)
    age: Optional[int] = Field(default=None, ge=10, le=120)
    equipment: List[str] = []


class UserProfileResponse(_OrmBase, UserProfileUpdate):
    user_id: UUID


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

class RouteResponse(_OrmBase):
    id: UUID
    name: str
    distance_km: Optional[int] = None
    elevation_gain: Optional[int] = None
    max_elevation: Optional[int] = None
    difficulty: Optional[int] = None
    duration_days: Optional[int] = None
    required_equipment: Optional[List[str]] = None
    winter_equipment: Optional[List[str]] = None
    elevation_profile: Optional[list] = None
    region_id: Optional[UUID] = None
    region_name: Optional[str] = None
    coordinates: Optional[List[List[float]]] = None


class ScoreComponent(BaseModel):
    label: str
    score: float
    weight: float
    explanation: str


class RouteRecommendation(RouteResponse):
    score: float
    safety_level: str
    safety_score: int
    risks: list
    score_breakdown: List[ScoreComponent] = []
    weather: Optional[dict] = None


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------

class RecommendRequest(BaseModel):
    planned_date: date


# ---------------------------------------------------------------------------
# Plans
# ---------------------------------------------------------------------------

class PlanCreate(BaseModel):
    route_id: UUID
    planned_date: date
    notes: Optional[str] = None


class PlanStatusUpdate(BaseModel):
    status: str


class PlanNotesUpdate(BaseModel):
    notes: Optional[str] = None


class PlanResponse(_OrmBase):
    id: UUID
    route_id: UUID
    planned_date: date
    status: str
    safety_report: Optional[dict] = None
    notes: Optional[str] = None
