from datetime import datetime
from typing import Any


async def recompute_daily_summary(db: Any, user_id: str, date: str) -> dict:
    user = await db.users.find_one({"firebase_uid": user_id})
    plan = (user or {}).get("plan", {})
    foods = await db.food_entries.find({"user_id": user_id, "date": date}).to_list(length=500)
    exercises = await db.exercise_entries.find({"user_id": user_id, "date": date}).to_list(length=500)

    consumed = sum(item.get("calories", 0) for item in foods)
    protein = sum(item.get("protein_g", 0) for item in foods)
    fat = sum(item.get("fat_g", 0) for item in foods)
    carbs = sum(item.get("carbs_g", 0) for item in foods)
    fiber = sum(item.get("fiber_g", 0) for item in foods)
    burned = sum(item.get("calories_burned", 0) for item in exercises)
    target = plan.get("daily_calorie_target", 0)
    tdee = plan.get("tdee", 0)
    net_deficit = max((tdee + burned) - consumed, 0) if tdee else 0

    summary = {
        "user_id": user_id,
        "date": date,
        "calories_consumed": round(consumed, 2),
        "calories_burned": round(burned, 2),
        "net_deficit": round(net_deficit, 2),
        "protein_g": round(protein, 2),
        "fat_g": round(fat, 2),
        "carbs_g": round(carbs, 2),
        "fiber_g": round(fiber, 2),
        "target_calories": target,
        "burn_goal": plan.get("daily_burn_goal_calories", 0),
        "status": "green" if target and consumed <= target else "red",
        "updated_at": datetime.utcnow(),
    }
    await db.daily_summaries.update_one(
        {"user_id": user_id, "date": date},
        {"$set": summary},
        upsert=True,
    )
    return summary

