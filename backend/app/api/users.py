from fastapi import APIRouter, HTTPException, Response

from app.api.dependencies import CurrentUser, Database, RecordId
from app.crud import users
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["Пользователи"])


def check_owner(user_id, user):
    if user_id != user.id:
        raise HTTPException(403, "Нет доступа к чужому профилю")


@router.get("", response_model=list[UserRead])
def list_users(user: CurrentUser):
    return [user]


@router.get("/{user_id}", response_model=UserRead)
def read_user(user_id: RecordId, user: CurrentUser):
    check_owner(user_id, user)
    return user


@router.put("/{user_id}", response_model=UserRead)
def update_user(user_id: RecordId, data: UserUpdate, db: Database, user: CurrentUser):
    check_owner(user_id, user)
    return users.update_user(db, user_id, data)


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: RecordId, db: Database, user: CurrentUser):
    check_owner(user_id, user)
    users.delete_user(db, user_id)
    return Response(status_code=204)
