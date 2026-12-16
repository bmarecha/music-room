from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    project_name: str = "Music Room API"
    api_v1_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:8081"

    postgres_user: str = "musicroom"
    postgres_password: str = "musicroom"
    postgres_db: str = "musicroom"
    postgres_host: str = "db"
    postgres_port: int = 5432

    secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    auth_rate_limit_attempts: int = 10
    auth_rate_limit_window_seconds: int = 60
    db_pool_size: int = 20
    db_max_overflow: int = 20
    email_token_expire_hours: int = 24
    reset_token_expire_minutes: int = 60

    email_enabled: bool = True
    email_service: str = "smtp"
    email_host: str = ""
    email_port: int = 587
    email_secure: bool = False
    email_user: str = ""
    email_pass: str = ""
    email_from: str = ""

    google_client_id: str = ""
    audius_api_key: str = ""
    oauth_web_id: str = ""
    oauth_web_secret: str = ""
    allow_mock_oauth: bool = False
    cors_origins: list[str] = ["*"]

    @property
    def allowed_google_client_ids(self) -> set[str]:
        return {cid for cid in (self.oauth_web_id, self.google_client_id) if cid}

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
