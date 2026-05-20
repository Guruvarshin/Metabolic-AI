from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import serialize_doc, serialize_docs
from app.schemas.api import WeightLogCreate
from app.services.rewards import award_weight_milestones
from app.services.summaries import recompute_daily_summary

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/summary")
async def get_summary(request: Request, date: str, user: AuthUser = Depends(get_current_user)):
    db = request.app.state.db
    user_doc = await db.users.find_one({"firebase_uid": user.uid})
    if not user_doc or not user_doc.get("profile"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile required")
    summary = await recompute_daily_summary(db, user.uid, date)
    foods = await db.food_entries.find({"user_id": user.uid, "date": date}).to_list(length=500)
    exercises = await db.exercise_entries.find({"user_id": user.uid, "date": date}).to_list(length=500)
    return {
        "profile": user_doc.get("profile"),
        "plan": user_doc.get("plan", {}),
        "summary": summary,
        "food_entries": serialize_docs(foods),
        "exercise_entries": serialize_docs(exercises),
    }


@router.get("/history")
async def get_history(request: Request, days: int = 30, user: AuthUser = Depends(get_current_user)):
    db = request.app.state.db
    days = max(1, min(days, 365))
    start = (datetime.utcnow().date() - timedelta(days=days)).isoformat()
    summaries = await db.daily_summaries.find({"user_id": user.uid, "date": {"$gte": start}}).sort("date", 1).to_list(500)
    weights = await db.weight_logs.find({"user_id": user.uid, "date": {"$gte": start}}).sort("date", 1).to_list(500)
    rewards = await db.rewards.find({"user_id": user.uid}).sort("earned_at", -1).to_list(500)
    return {
        "summaries": serialize_docs(summaries),
        "weights": serialize_docs(weights),
        "rewards": serialize_docs(rewards),
    }


@router.post("/weight", status_code=status.HTTP_201_CREATED)
async def log_weight(payload: WeightLogCreate, request: Request, user: AuthUser = Depends(get_current_user)):
    db = request.app.state.db
    user_doc = await db.users.find_one({"firebase_uid": user.uid})
    if not user_doc or not user_doc.get("profile"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile required")
    doc = {
        "user_id": user.uid,
        "date": payload.date,
        "weight_kg": payload.weight_kg,
        "notes": payload.notes,
        "created_at": datetime.utcnow(),
    }
    result = await db.weight_logs.insert_one(doc)
    await db.users.update_one(
        {"firebase_uid": user.uid},
        {"$set": {"profile.weight_kg": payload.weight_kg, "updated_at": datetime.utcnow()}},
    )
    rewards = await award_weight_milestones(db, user_doc, payload.weight_kg)
    return {"weight_log": serialize_doc(await db.weight_logs.find_one({"_id": result.inserted_id})), "new_rewards": rewards}
