from datetime import datetime

from fastapi import APIRouter, Depends, Request

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import serialize_doc
from app.schemas.api import SessionResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/session", response_model=SessionResponse)
async def create_session(request: Request, user: AuthUser = Depends(get_current_user)) -> SessionResponse:
    db = request.app.state.db
    existing = await db.users.find_one({"firebase_uid": user.uid})
    update = {
        "$set": {
            "firebase_uid": user.uid,
            "email": user.email,
            "name": user.name,
            "picture": user.picture,
            "last_login_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        },
        "$setOnInsert": {
            "created_at": datetime.utcnow(),
            "reward_points": 0,
        },
    }
    await db.users.update_one({"firebase_uid": user.uid}, update, upsert=True)
    existing = serialize_doc(await db.users.find_one({"firebase_uid": user.uid}))
    return SessionResponse(
        firebase_uid=user.uid,
        email=user.email,
        name=user.name,
        picture=user.picture,
        has_profile=bool((existing or {}).get("profile")),
    )

