from fastapi import APIRouter, Depends, HTTPException, Request, status
from firebase_admin import auth as firebase_auth
from firebase_admin import exceptions as firebase_exceptions

from app.core.firebase import AuthUser, get_current_user
from app.schemas.api import ApiMessage

router = APIRouter(prefix="/account", tags=["account"])


async def delete_user_application_data(db, firebase_uid: str) -> None:
    for collection in [
        db.food_entries,
        db.exercise_entries,
        db.weight_logs,
        db.daily_summaries,
        db.rewards,
        db.ai_runs,
    ]:
        await collection.delete_many({"user_id": firebase_uid})
    await db.users.delete_one({"firebase_uid": firebase_uid})


@router.delete("", response_model=ApiMessage)
async def delete_account(request: Request, user: AuthUser = Depends(get_current_user)) -> ApiMessage:
    db = request.app.state.db
    await delete_user_application_data(db, user.uid)

    try:
        firebase_auth.delete_user(user.uid)
    except firebase_auth.UserNotFoundError:
        pass
    except firebase_exceptions.FirebaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Application data was deleted, but Firebase account deletion failed. "
                f"Firebase error: {exc}"
            ),
        ) from exc

    return ApiMessage(message="Account, email identity, and application data deleted")
