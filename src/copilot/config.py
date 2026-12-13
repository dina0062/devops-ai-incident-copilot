from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = Field(default="local")
    confidence_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    llm_provider: str = Field(default="gemini")  # heuristic | openai | gemini
    llm_api_key: str = Field(default="")
    llm_model: str = Field(default="=gemini-2.5-flash")
    llm_timeout_seconds: float = Field(default=10.0, gt=0.0)


def get_settings() -> Settings:
    return Settings()
