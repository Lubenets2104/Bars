from fastapi import APIRouter

from app.schemas.tables import MvpSchemaResponse
from app.services import file_storage

router = APIRouter(prefix='/api/meta', tags=['meta'])


@router.get('/schema', response_model=MvpSchemaResponse)
async def schema():
    return file_storage.schema_description()
