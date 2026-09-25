from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    """Corpo da requisição de login."""

    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    """Corpo da requisição de cadastro (Spec 0005)."""

    email: EmailStr
    password: str = Field(min_length=8)


class UserOut(BaseModel):
    """Dados públicos do usuário retornados nas respostas de auth."""

    id: int
    email: EmailStr
    plan: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """Resposta do login com o par de tokens JWT."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
