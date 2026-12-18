from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr


class Settings(BaseSettings):
    """Membaca API key dan token dari environment atau file .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # SecretStr supaya nilai tidak ikut tercetak di log atau repr.
    gemini_api_key: SecretStr = SecretStr("")
    vt_api_key: SecretStr = SecretStr("")
    gsb_api_key: SecretStr = SecretStr("")
    telegram_bot_token: SecretStr = SecretStr("")
    telegram_chat_id: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"


settings = Settings()
