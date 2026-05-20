from fastapi import APIRouter, Depends, Request

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import serialize_docs

router = APIRouter(prefix="/rewards", tags=["rewards"])


@router.get("")
async def list_rewards(request: Request, user: AuthUser = Depends(get_current_user)):
    docs = await request.app.state.db.rewards.find({"user_id": user.uid}).sort("earned_at", -1).to_list(500)
    return serialize_docs(docs)

