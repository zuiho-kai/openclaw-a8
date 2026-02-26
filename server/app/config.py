from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./openclaw_test.db"
    database_url_sync: str = "sqlite:///./openclaw_test.db"
    jwt_secret: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days
    initial_credit: int = 1000
    environment: str = "dev"

    model_config = {"env_file": ".env"}


settings = Settings()
