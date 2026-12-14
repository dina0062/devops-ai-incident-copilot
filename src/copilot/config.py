from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = Field(default="local")
    confidence_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    llm_provider: str = Field(default="heuristic")  # heuristic | openai | gemini
    llm_api_key: str = Field(default="")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_timeout_seconds: float = Field(default=10.0, gt=0.0)

    # Prometheus settings
    prometheus_url: str = Field(default="http://prometheus:9090")
    prometheus_enabled: bool = Field(default=False)
    prometheus_timeout_seconds: float = Field(default=5.0, gt=0.0)

    # GitHub PR settings
    github_pr_enabled: bool = Field(default=False)
    github_token: str = Field(default="")
    github_repository: str = Field(default="")  # format: owner/repo
    github_base_branch: str = Field(default="main")
    github_timeout_seconds: float = Field(default=10.0, gt=0.0)


def get_settings() -> Settings:
    return Settings()
