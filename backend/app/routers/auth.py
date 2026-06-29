from fastapi import APIRouter

from app.schemas.auth import LoginRequest, LoginResponse, UserProfile
from app.services import file_storage

router = APIRouter(prefix='/api/auth', tags=['auth'])


@router.get('/users', response_model=list[UserProfile])
async def list_demo_users():
    return file_storage.list_users()


@router.post('/login', response_model=LoginResponse)
async def login(payload: LoginRequest):
    return LoginResponse(user=file_storage.get_user(payload.userId))


@router.get('/me', response_model=UserProfile)
async def me(user_id: str = 'user-intern'):
    return file_storage.get_user(user_id)
