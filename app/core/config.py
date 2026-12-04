from pydantic_settings import BaseSettings,SettingsConfigDict
from pydantic.fields import Field,Mapping

class Settings(BaseSettings):

    APP_NAME: str

    DATABASE_HOST: str
    DATABASE_PORT: str
    DATABASE_USER: str
    DATABASE_PASSWORD: str
    DATABASE_NAME: str
    DATABASE_SCHEMA: str

    WORKER_COUNT: int = 3
    WORKER_POLL_INTERVAL_SECONDS: int = 5
    FETCH_CHUNK_SIZE: int = 10000
    REPORT_STORAGE_PATH: str = "./reports"

    model_config = SettingsConfigDict(
        env_file=".env",
        enable_decoding="utf-8",
        extra="ignore"
    )

settings = Settings()