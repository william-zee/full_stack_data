import logging

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    DATABASE_URL: str
    SQL_ECHO: bool = False
    JWT_SECRET: str
    JWT_EXPIRE_MINUTES: int = 60
    TEST_DATABASE_URL: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def warn_weak_jwt_secret(self) -> "Settings":
        if self.JWT_SECRET.startswith("CHANGE_ME") or len(self.JWT_SECRET) < 32:
            logger.warning(
                "JWT_SECRET utilise une valeur d'exemple ou trop courte ; "
                "remplacez-la par un secret aléatoire hors développement local."
            )
        return self


settings = Settings()