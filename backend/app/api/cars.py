from fastapi import APIRouter, Response, HTTPException

from app.api.dependencies import CurrentUser, Database, Limit, Offset, RecordId, ParentId
from app.crud import cars
from app.schemas.common import ErrorResponse
from app.schemas.car import CarCreate, CarRead, CarUpdate

router = APIRouter(
    prefix="/cars",
    tags=["Автомобили"],
    responses={
        404: {"model": ErrorResponse, "description": "Запись не найдена"},
        409: {"model": ErrorResponse, "description": "Конфликт данных"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        503: {"model": ErrorResponse, "description": "База данных недоступна"},
    },
)


@router.get("", response_model=list[CarRead], summary="Получить список")
def list_cars(db: Database, user: CurrentUser, offset: Offset = 0, limit: Limit = 20, user_id: ParentId = None):
    if user_id is not None and user_id != user.id:
        raise HTTPException(403, "Нет доступа к чужим автомобилям")
    return cars.get_cars(db, offset, limit, user.id)


@router.get("/{car_id}", response_model=CarRead, summary="Получить запись")
def read_car(car_id: RecordId, db: Database, user: CurrentUser):
    check_owner(db, car_id, user.id)
    return cars.get_car(db, car_id)


@router.post("", response_model=CarRead, status_code=201, summary="Создать запись")
def create_car(data: CarCreate, db: Database, user: CurrentUser):
    if data.user_id != user.id:
        raise HTTPException(403, "Нельзя создать автомобиль для другого пользователя")
    return cars.create_car(db, data)


@router.put("/{car_id}", response_model=CarRead, summary="Изменить запись полностью")
def update_car(car_id: RecordId, data: CarUpdate, db: Database, user: CurrentUser):
    check_owner(db, car_id, user.id)
    if data.user_id != user.id:
        raise HTTPException(403, "Нельзя изменить владельца")
    return cars.update_car(db, car_id, data)


@router.delete("/{car_id}", status_code=204, summary="Удалить запись")
def delete_car(car_id: RecordId, db: Database, user: CurrentUser):
    check_owner(db, car_id, user.id)
    cars.delete_car(db, car_id)
    return Response(status_code=204)


def check_owner(db, car_id, user_id):
    car = cars.get_car(db, car_id)
    if car.user_id != user_id:
        raise HTTPException(403, "Нет доступа к чужому автомобилю")
