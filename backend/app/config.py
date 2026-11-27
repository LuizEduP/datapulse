import logging
import re
import secrets

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# Valores que não podem assinar sessões (vazio ou o antigo padrão público).
INSECURE_SECRETS = {"", "dev-only-secret-change-me"}


class Settings(BaseSettings):
    """Configurações da aplicação, lidas do ambiente e do arquivo .env."""

    app_name: str = "DataPulse API"
    database_url: str = "sqlite:///./dev.db"

    # Login com Google (Spec 0059): ID do cliente OAuth do tipo "Aplicativo da Web".
    google_client_id: str = ""

    # Quem pode entrar (Spec 0062): e-mails ou domínios ("@escola.br") separados
    # por vírgula. Vazio = qualquer conta Google.
    allowed_emails: str = ""

    # Sessão da própria API, emitida depois que o Google confirma o usuário.
    jwt_secret_key: str = Field(default="", validate_default=True)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("jwt_secret_key")
    @classmethod
    def _require_strong_secret(cls, value: str) -> str:
        """Sem segredo próprio, gera um aleatório (as sessões caem ao reiniciar)."""
        if value in INSECURE_SECRETS:
            logger.warning(
                "JWT_SECRET_KEY não definido: usando um segredo temporário. "
                "Defina um valor no .env para manter as sessões entre reinícios."
            )
            return secrets.token_urlsafe(48)
        return value

    def is_email_allowed(self, email: str) -> bool:
        """Confere o e-mail (ou o domínio dele) na lista `ALLOWED_EMAILS`."""
        rules = {
            item.strip("\"'").lower()
            for item in re.split(r"[,;\s]+", self.allowed_emails)
        } - {""}
        if not rules:
            return True
        email = email.lower()
        return email in rules or email[email.rfind("@") :] in rules


settings = Settings()
