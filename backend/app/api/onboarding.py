from datetime import datetime

from fastapi import APIRouter, Depends, Request

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import serialize_doc
from app.schemas.api import OnboardingProfile

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


@router.post("/plan")
async def create_plan(
    payload: OnboardingProfile,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    profile = payload.model_dump()
    existing = await db.users.find_one({"firebase_uid": user.uid})
    profile["start_weight_kg"] = (existing or {}).get("profile", {}).get("start_weight_kg", profile["weight_kg"])
    plan_result = await request.app.state.workflows.build_plan(user.uid, profile)

    await db.users.update_one(
        {"firebase_uid": user.uid},
        {
            "$set": {
                "firebase_uid": user.uid,
                "email": user.email,
                "name": user.name or profile["name"],
                "picture": user.picture,
                "profile": profile,
                "plan": plan_result["plan"],
                "plan_explanation": plan_result["explanation"],
                "updated_at": datetime.utcnow(),
            },
            "$setOnInsert": {"created_at": datetime.utcnow(), "reward_points": 0},
        },
        upsert=True,
    )
    return serialize_doc(await db.users.find_one({"firebase_uid": user.uid}))

