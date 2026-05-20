from dataclasses import dataclass
import logging

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth, credentials
from firebase_admin import exceptions as firebase_exceptions

from app.core.config import Settings


security = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuthUser:
    uid: str
    email: str | None
    name: str | None
    picture: str | None


def initialize_firebase(settings: Settings) -> None:
    if firebase_admin._apps:
        return
    cred = credentials.Certificate(settings.firebase_credentials)
    firebase_admin.initialize_app(cred)


async def get_current_user(
    credentials_value: HTTPAuthorizationCredentials | None = Depends(security),
) -> AuthUser:
    if not credentials_value or credentials_value.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    try:
        decoded = auth.verify_id_token(
            credentials_value.credentials,
            check_revoked=True,
            clock_skew_seconds=10,
        )
    except auth.RevokedIdTokenError as exc:
        logger.warning("Firebase auth failed: revoked token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Firebase token was revoked") from exc
    except auth.ExpiredIdTokenError as exc:
        logger.warning("Firebase auth failed: expired token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Firebase token expired") from exc
    except auth.InvalidIdTokenError as exc:
        logger.warning("Firebase auth failed: invalid token: %s", exc)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid Firebase token: {exc}") from exc
    except firebase_exceptions.FirebaseError as exc:
        logger.warning("Firebase auth failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Firebase verification failed: {exc}") from exc
    except Exception as exc:
        logger.exception("Firebase auth failed unexpectedly")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Firebase verification error: {exc}") from exc

    return AuthUser(
        uid=decoded["uid"],
        email=decoded.get("email"),
        name=decoded.get("name"),
        picture=decoded.get("picture"),
    )
