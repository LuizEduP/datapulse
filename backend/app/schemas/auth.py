from pydantic import BaseModel, ConfigDict, Field


class GoogleLoginRequest(BaseModel):
    """ID token devolvido pelo botão "Fazer login com o Google"."""

    credential: str = Field(min_length=1, max_length=8192)


class AuthConfig(BaseModel):
    """Configuração pública de que a tela de login precisa."""

    google_client_id: str


class UserOut(BaseModel):
    """Dados do próprio usuário retornados no login."""

    id: int
    email: str
    name: str
    picture: str | None = None
    plan: str

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """Resposta do login com o access token da API."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
