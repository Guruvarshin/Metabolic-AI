from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import serialize_doc
from app.schemas.api import ApiMessage, ProfileUpdate
from app.services.calculations import calculate_plan

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("")
async def get_profile(request: Request, user: AuthUser = Depends(get_current_user)):
    doc = serialize_doc(await request.app.state.db.users.find_one({"firebase_uid": user.uid}))
    if not doc or not doc.get("profile"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return doc


@router.put("")
async def update_profile(
    payload: ProfileUpdate,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    doc = await db.users.find_one({"firebase_uid": user.uid})
    if not doc or not doc.get("profile"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    updates = payload.model_dump(exclude_unset=True)
    profile = {**doc["profile"], **updates}
    profile.setdefault("start_weight_kg", doc["profile"].get("start_weight_kg", profile["weight_kg"]))
    plan = calculate_plan(profile)
    await db.users.update_one(
        {"firebase_uid": user.uid},
        {"$set": {"profile": profile, "plan": plan, "updated_at": datetime.utcnow()}},
    )
    return serialize_doc(await db.users.find_one({"firebase_uid": user.uid}))


@router.delete("", response_model=ApiMessage)
async def delete_profile(request: Request, user: AuthUser = Depends(get_current_user)) -> ApiMessage:
    db = request.app.state.db
    for collection in [
        db.food_entries,
        db.exercise_entries,
        db.weight_logs,
        db.daily_summaries,
        db.rewards,
        db.ai_runs,
    ]:
        await collection.delete_many({"user_id": user.uid})
    await db.users.delete_one({"firebase_uid": user.uid})
    return ApiMessage(message="Profile and application data deleted")

