from typing import Annotated

from fastapi import Depends, Path, Query
from sqlalchemy.orm import Session
import jwt
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import get_db
from app.config import settings
from app.models import AuthSession, User
from app.security import is_active, unauthorized

Database = Annotated[Session, Depends(get_db)]
RecordId = Annotated[int, Path(gt=0)]
Offset = Annotated[int, Query(ge=0)]
Limit = Annotated[int, Query(ge=1, le=100)]
ParentId = Annotated[int | None, Query(gt=0)]

bearer = HTTPBearer(auto_error=False)


def get_current_user(db: Database, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise unauthorized()
    try:
        data = jwt.decode(credentials.credentials, settings.jwt_secret.get_secret_value(), algorithms=["HS256"],
                          options={"require": ["sub", "sid", "exp", "iat", "type"]})
        user_id = int(data["sub"])
        if data["type"] != "access" or not isinstance(data["sid"], str):
            raise unauthorized()
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized()
    session = db.get(AuthSession, data["sid"])
    if not is_active(session) or session.user_id != user_id:
        raise unauthorized()
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
