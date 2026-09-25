from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da aplicação, lidas do ambiente e do arquivo .env."""

    app_name: str = "DataPulse API"
    database_url: str = "sqlite:///./dev.db"

    # Autenticação (Spec 0004). Em produção, JWT_SECRET_KEY deve vir do
    # ambiente/cofre e nunca ser commitada com o valor padrão abaixo.
    jwt_secret_key: str = "dev-only-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # Usuário de demonstração criado no primeiro start (apenas para
    # desenvolvimento/apresentação local; cadastro real chega na Spec 0005).
    demo_user_email: str = "demo@datapulse.app"
    demo_user_password: str = "demo1234"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
