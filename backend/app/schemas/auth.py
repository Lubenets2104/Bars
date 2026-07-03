from pydantic import BaseModel


class UserProfile(BaseModel):
    id: str
    name: str
    email: str
    role: str
    roleLabel: str
    department: str
    departmentId: str
    position: str
    isActive: bool = True


class LoginRequest(BaseModel):
    userId: str


class LoginResponse(BaseModel):
    user: UserProfile
