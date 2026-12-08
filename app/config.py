from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Distributed Job Queue"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False

    database_url: str
    redis_url: str | None = None
    test_database_url: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="JQ_",
        extra="ignore"
    )


settings = Settings()