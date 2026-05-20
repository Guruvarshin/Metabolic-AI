from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SessionResponse(BaseModel):
    firebase_uid: str
    email: str | None = None
    name: str | None = None
    picture: str | None = None
    has_profile: bool


class OnboardingProfile(BaseModel):
    name: str
    age: int = Field(ge=13, le=100)
    gender: Literal["male", "female", "other"]
    height_cm: float = Field(gt=80, lt=260)
    weight_kg: float = Field(gt=25, lt=350)
    target_weight_kg: float = Field(gt=25, lt=350)
    activity_level: Literal["sedentary", "light", "moderate", "active", "very_active"]
    wake_time: str
    sleep_time: str
    diet_preference: str
    allergies: list[str] = []
    intermittent_fasting: Literal["none", "16_8", "18_6", "20_4", "omad"] = "none"
    weight_loss_phase: Literal["healthy", "fast", "express"] = "healthy"


class ProfileUpdate(BaseModel):
    name: str | None = None
    age: int | None = Field(default=None, ge=13, le=100)
    gender: Literal["male", "female", "other"] | None = None
    height_cm: float | None = Field(default=None, gt=80, lt=260)
    weight_kg: float | None = Field(default=None, gt=25, lt=350)
    target_weight_kg: float | None = Field(default=None, gt=25, lt=350)
    activity_level: Literal["sedentary", "light", "moderate", "active", "very_active"] | None = None
    wake_time: str | None = None
    sleep_time: str | None = None
    diet_preference: str | None = None
    allergies: list[str] | None = None
    intermittent_fasting: Literal["none", "16_8", "18_6", "20_4", "omad"] | None = None
    weight_loss_phase: Literal["healthy", "fast", "express"] | None = None


class ParseRequest(BaseModel):
    input_text: str = Field(min_length=2, max_length=500)
    date: str | None = None
    meal_type: str | None = None
    time: str | None = None


class FoodEntryCreate(BaseModel):
    date: str
    meal_type: Literal["breakfast", "lunch", "snacks", "dinner"]
    food_name: str
    quantity: float = Field(gt=0)
    unit: str
    time_eaten: str
    notes: str | None = None
    nutrition: dict[str, Any] | None = None


class FoodEntryUpdate(BaseModel):
    date: str | None = None
    meal_type: Literal["breakfast", "lunch", "snacks", "dinner"] | None = None
    food_name: str | None = None
    quantity: float | None = Field(default=None, gt=0)
    unit: str | None = None
    time_eaten: str | None = None
    notes: str | None = None


class FoodRecalculateRequest(BaseModel):
    entry_id: str | None = None
    food_name: str | None = None
    quantity: float | None = Field(default=None, gt=0)
    unit: str | None = None


class ExerciseEntryCreate(BaseModel):
    date: str
    exercise_name: str
    sets: int | None = Field(default=None, ge=1)
    reps: int | None = Field(default=None, ge=1)
    duration_minutes: float | None = Field(default=None, gt=0)
    steps: int | None = Field(default=None, ge=1)
    intensity: Literal["light", "moderate", "intense"] | None = "moderate"
    time_logged: str
    notes: str | None = None
    met_value: float | None = None


class ExerciseEntryUpdate(BaseModel):
    date: str | None = None
    exercise_name: str | None = None
    sets: int | None = Field(default=None, ge=1)
    reps: int | None = Field(default=None, ge=1)
    duration_minutes: float | None = Field(default=None, gt=0)
    steps: int | None = Field(default=None, ge=1)
    intensity: Literal["light", "moderate", "intense"] | None = None
    time_logged: str | None = None
    notes: str | None = None


class ExerciseRecalculateRequest(BaseModel):
    entry_id: str | None = None
    exercise_name: str | None = None
    duration_minutes: float | None = Field(default=None, gt=0)
    steps: int | None = Field(default=None, ge=1)
    intensity: Literal["light", "moderate", "intense"] | None = "moderate"


class WeightLogCreate(BaseModel):
    date: str
    weight_kg: float = Field(gt=25, lt=350)
    notes: str | None = None


class ApiMessage(BaseModel):
    message: str


def now_utc() -> datetime:
    return datetime.utcnow()
