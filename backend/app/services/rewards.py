from datetime import datetime
from typing import Any

from app.services.calculations import kg_milestones


async def award_weight_milestones(db: Any, user: dict, latest_weight_kg: float) -> list[dict]:
    user_id = user["firebase_uid"]
    start_weight = user.get("profile", {}).get("start_weight_kg") or user.get("profile", {}).get("weight_kg")
    if not start_weight:
        return []

    milestone_count = kg_milestones(float(start_weight), latest_weight_kg)
    rewards = []
    for milestone in range(1, milestone_count + 1):
        reward = {
            "user_id": user_id,
            "reward_key": f"kg:{milestone}",
            "reward_type": "kg_milestone",
            "kg_milestone": milestone,
            "points": 100,
            "title": f"{milestone} kg milestone",
            "description": f"Verified weight loss reached {milestone} kg.",
            "earned_at": datetime.utcnow(),
        }
        result = await db.rewards.update_one(
            {"user_id": user_id, "reward_key": reward["reward_key"]},
            {"$setOnInsert": reward},
            upsert=True,
        )
        if result.upserted_id:
            rewards.append(reward)

    if rewards:
        await db.users.update_one(
            {"firebase_uid": user_id},
            {
                "$inc": {"reward_points": sum(item["points"] for item in rewards)},
                "$set": {"updated_at": datetime.utcnow()},
            },
        )
    return rewards

