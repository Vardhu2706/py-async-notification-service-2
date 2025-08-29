from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")
    
    # MongoDB
    MONGO_URI: str = Field(..., alias="MONGO_URI")
    MONGO_DB: str = Field(default="notifv2", alias="MONGO_DB")
    
    # JWT
    JWT_SECRET: str = Field(..., alias="JWT_SECRET")
    JWT_ALG: str = Field(default="HS256", alias="JWT_ALG")
    JWT_EXPIRE_MINUTES: int = Field(default=60, alias="JWT_EXPIRE_MINUTES")
    
    # Postgres
    PG_DSN: str = Field(..., alias="PG_DSN")
    RABBIT_URL: str = Field(..., alias="RABBIT_URL") 
    
    # Optional SMTP
    SMTP_HOST: str | None = None
    SMTP_PORT: int | None = None
    SMTP_USER: str | None = None
    SMTP_PASS: str | None = None
    DEFAULT_FROM: str | None = None
    
settings = Settings()