from datetime import datetime, timedelta
from math import floor


ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}

PHASE_DEFICITS = {
    "healthy": 0.20,
    "fast": 0.30,
    "express": 0.40,
}

FIBER_TARGETS = {
    "male": 38,
    "female": 25,
    "other": 30,
}

MET_VALUES = {
    "walking": {"light": 2.8, "moderate": 3.5, "intense": 4.3},
    "running": {"light": 6.0, "moderate": 8.3, "intense": 11.5},
    "cycling": {"light": 4.0, "moderate": 7.5, "intense": 10.0},
    "swimming": {"light": 5.8, "moderate": 8.0, "intense": 10.0},
    "strength training": {"light": 3.5, "moderate": 5.0, "intense": 6.0},
    "yoga": {"light": 2.3, "moderate": 3.0, "intense": 4.0},
    "jump rope": {"light": 8.8, "moderate": 11.0, "intense": 12.3},
    "steps": {"light": 2.8, "moderate": 3.5, "intense": 4.3},
}


def calculate_bmr(weight_kg: float, height_cm: float, age: int, gender: str) -> float:
    gender_key = gender.lower()
    if gender_key == "male":
        value = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    elif gender_key == "female":
        value = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    else:
        male = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
        female = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
        value = (male + female) / 2
    return round(max(value, 1000), 1)


def calculate_tdee(bmr: float, activity_level: str) -> float:
    return round(bmr * ACTIVITY_FACTORS.get(activity_level, ACTIVITY_FACTORS["moderate"]), 1)


def calculate_macros(calorie_target: float, weight_kg: float, gender: str) -> dict[str, float]:
    protein_g = min(weight_kg * 2.0, calorie_target * 0.35 / 4)
    fat_g = max(weight_kg * 0.7, calorie_target * 0.20 / 9)
    remaining = max(calorie_target - protein_g * 4 - fat_g * 9, 0)
    carbs_g = remaining / 4
    return {
        "protein_g": round(protein_g, 1),
        "fat_g": round(fat_g, 1),
        "carbs_g": round(carbs_g, 1),
        "fiber_g": FIBER_TARGETS.get(gender.lower(), 30),
    }


def calculate_plan(profile: dict) -> dict:
    bmr = calculate_bmr(profile["weight_kg"], profile["height_cm"], profile["age"], profile["gender"])
    tdee = calculate_tdee(bmr, profile["activity_level"])
    deficit_ratio = PHASE_DEFICITS.get(profile["weight_loss_phase"], PHASE_DEFICITS["healthy"])
    daily_deficit = round(tdee * deficit_ratio, 1)
    calorie_target = round(tdee - daily_deficit, 1)
    burn_goal = round(max(150, daily_deficit * 0.30), 1)
    macros = calculate_macros(calorie_target, profile["weight_kg"], profile["gender"])
    kg_to_goal = max(profile["weight_kg"] - profile["target_weight_kg"], 0)
    estimated_days = int(max(1, round((kg_to_goal * 7700) / max(daily_deficit, 1)))) if kg_to_goal else 0

    return {
        "bmr": bmr,
        "tdee": tdee,
        "daily_calorie_deficit": daily_deficit,
        "daily_calorie_target": calorie_target,
        "daily_burn_goal_calories": burn_goal,
        "estimated_days_to_goal": estimated_days,
        "estimated_goal_date": (datetime.utcnow() + timedelta(days=estimated_days)).date().isoformat()
        if estimated_days
        else datetime.utcnow().date().isoformat(),
        "meal_timings": calculate_meal_timings(
            profile["wake_time"],
            profile["sleep_time"],
            profile.get("intermittent_fasting"),
        ),
        "fasting_window": calculate_fasting_window(profile["wake_time"], profile.get("intermittent_fasting")),
        **macros,
    }


def calculate_meal_timings(wake_time: str, sleep_time: str, fasting: str | None = None) -> dict[str, str]:
    del sleep_time
    wake = datetime.strptime(wake_time, "%H:%M")
    if not fasting or fasting == "none":
        offsets = {"breakfast": 1, "lunch": 5, "snacks": 9, "dinner": 13}
    elif fasting == "omad":
        offsets = {"breakfast": 6, "lunch": 6, "snacks": 6, "dinner": 6}
    else:
        offsets = {"breakfast": 4, "lunch": 6, "snacks": 8, "dinner": 10}
    return {meal: (wake + timedelta(hours=hours)).strftime("%H:%M") for meal, hours in offsets.items()}


def calculate_fasting_window(wake_time: str, fasting: str | None) -> dict[str, str] | None:
    windows = {"16_8": 8, "18_6": 6, "20_4": 4, "omad": 1}
    if not fasting or fasting == "none" or fasting not in windows:
        return None
    wake = datetime.strptime(wake_time, "%H:%M")
    eating_start = wake + timedelta(hours=4)
    eating_end = eating_start + timedelta(hours=windows[fasting])
    return {
        "eating_start": eating_start.strftime("%H:%M"),
        "eating_end": eating_end.strftime("%H:%M"),
        "fasting_start": eating_end.strftime("%H:%M"),
        "fasting_end": eating_start.strftime("%H:%M"),
    }


def calories_burned_met(met: float, weight_kg: float, duration_minutes: float) -> float:
    return round(met * weight_kg * (duration_minutes / 60), 1)


def resolve_met(exercise_name: str, intensity: str | None = None, retrieved_met: float | None = None) -> float:
    if retrieved_met:
        return float(retrieved_met)
    normalized = exercise_name.lower().strip()
    level = intensity or "moderate"
    for key, values in MET_VALUES.items():
        if key in normalized or normalized in key:
            return values.get(level, values["moderate"])
    return 4.0


def estimate_steps_duration_minutes(steps: int) -> float:
    return round(max(steps / 100, 1), 1)


def kg_milestones(start_weight_kg: float, latest_weight_kg: float) -> int:
    return max(0, floor(start_weight_kg - latest_weight_kg))

