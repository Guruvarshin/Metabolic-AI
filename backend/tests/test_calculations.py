from app.services.calculations import (
    calculate_bmr,
    calculate_plan,
    calories_burned_met,
    kg_milestones,
)


def test_bmr_is_deterministic():
    assert calculate_bmr(80, 180, 30, "male") == 1780.0


def test_plan_contains_targets():
    plan = calculate_plan(
        {
            "age": 30,
            "gender": "female",
            "height_cm": 165,
            "weight_kg": 75,
            "target_weight_kg": 65,
            "activity_level": "moderate",
            "wake_time": "07:00",
            "sleep_time": "23:00",
            "diet_preference": "vegetarian",
            "allergies": [],
            "intermittent_fasting": "16_8",
            "weight_loss_phase": "healthy",
        }
    )
    assert plan["daily_calorie_target"] > 0
    assert plan["daily_calorie_deficit"] > 0
    assert plan["protein_g"] > 0
    assert plan["fasting_window"]["eating_start"] == "11:00"


def test_met_burn_formula():
    assert calories_burned_met(5, 80, 30) == 200


def test_milestones_floor_verified_weight_loss():
    assert kg_milestones(90, 86.2) == 3

