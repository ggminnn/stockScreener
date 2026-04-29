import re

from pydantic_settings import BaseSettings, SettingsConfigDict


def _camelToUpperSnake(name: str) -> str:
    """anthropicApiKey → ANTHROPIC_API_KEY"""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return s.upper()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        alias_generator=_camelToUpperSnake,
        populate_by_name=True,
    )

    anthropicApiKey: str
    telegramBotToken: str
    telegramChatId: str
    databaseUrl: str = "postgresql://screener:screener@localhost:5432/stockscreener"

    scheduleHour: int = 9
    scheduleMinute: int = 30

    perMax: float = 15.0
    pbrMax: float = 1.5
    roeMin: float = 10.0


settings = Settings()
