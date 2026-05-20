from datetime import datetime
from typing import Any, TypedDict


class UserDocument(TypedDict, total=False):
    firebase_uid: str
    email: str | None
    name: str | None
    picture: str | None
    profile: dict[str, Any]
    plan: dict[str, Any]
    plan_explanation: dict[str, Any]
    reward_points: int
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime


class FoodEntryDocument(TypedDict, total=False):
    user_id: str
    date: str
    meal_type: str
    food_name: str
    quantity: float
    unit: str
    time_eaten: str
    calories: float
    protein_g: float
    fat_g: float
    carbs_g: float
    fiber_g: float
    source: str
    nutrition_model: str | None
    unit_assumption: str | None
    calculation_basis: str | None
    nutrition_assumptions: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ExerciseEntryDocument(TypedDict, total=False):
    user_id: str
    date: str
    exercise_name: str
    sets: int | None
    reps: int | None
    duration_minutes: float
    steps: int | None
    intensity: str | None
    time_logged: str
    met_value: float
    calories_burned: float
    source: str | None
    burn_model: str | None
    burn_assumptions: str | None
    calculation_basis: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class DailySummaryDocument(TypedDict, total=False):
    user_id: str
    date: str
    calories_consumed: float
    calories_burned: float
    net_deficit: float
    protein_g: float
    fat_g: float
    carbs_g: float
    fiber_g: float
    target_calories: float
    burn_goal: float
    status: str
    updated_at: datetime
