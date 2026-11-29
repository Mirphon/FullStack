from fastapi import APIRouter, Response

from app.api.dependencies import CurrentUser, Database, Limit, Offset, RecordId, ParentId
from app.crud import inspections
from app.api.cars import check_owner
from app.models import Car, Inspection
from sqlalchemy import select
from app.schemas.common import ErrorResponse
from app.schemas.inspection import InspectionCreate, InspectionRead, InspectionUpdate

router = APIRouter(
    prefix="/inspections",
    tags=["Осмотры"],
    responses={
        404: {"model": ErrorResponse, "description": "Запись не найдена"},
        409: {"model": ErrorResponse, "description": "Конфликт данных"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        503: {"model": ErrorResponse, "description": "База данных недоступна"},
    },
)


@router.get("", response_model=list[InspectionRead], summary="Получить список")
def list_inspections(db: Database, user: CurrentUser, offset: Offset = 0, limit: Limit = 20, car_id: ParentId = None):
    query = select(Inspection).join(Car).where(Car.user_id == user.id)
    if car_id is not None:
        check_owner(db, car_id, user.id)
        query = query.where(Inspection.car_id == car_id)
    return db.scalars(query.order_by(Inspection.id).offset(offset).limit(limit)).all()


@router.get("/{inspection_id}", response_model=InspectionRead, summary="Получить запись")
def read_inspection(inspection_id: RecordId, db: Database, user: CurrentUser):
    record = inspections.get_inspection(db, inspection_id)
    check_owner(db, record.car_id, user.id)
    return inspections.get_inspection(db, inspection_id)


@router.post("", response_model=InspectionRead, status_code=201, summary="Создать запись")
def create_inspection(data: InspectionCreate, db: Database, user: CurrentUser):
    check_owner(db, data.car_id, user.id)
    return inspections.create_inspection(db, data)


@router.put("/{inspection_id}", response_model=InspectionRead, summary="Изменить запись полностью")
def update_inspection(inspection_id: RecordId, data: InspectionUpdate, db: Database, user: CurrentUser):
    record = inspections.get_inspection(db, inspection_id)
    check_owner(db, record.car_id, user.id)
    check_owner(db, data.car_id, user.id)
    return inspections.update_inspection(db, inspection_id, data)


@router.delete("/{inspection_id}", status_code=204, summary="Удалить запись")
def delete_inspection(inspection_id: RecordId, db: Database, user: CurrentUser):
    record = inspections.get_inspection(db, inspection_id)
    check_owner(db, record.car_id, user.id)
    inspections.delete_inspection(db, inspection_id)
    return Response(status_code=204)
