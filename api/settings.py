from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    
    # MongoDB
    MONGO_URI: str = Field(..., alias="MONGO_URI")
    MONGO_DB: str = Field(default="notifv2", alias="MONGO_DB")
    
    # JWT
    JWT_SECRET: str = Field(..., alias="JWT_SECRET")
    JWT_ALG: str = Field(default="HS256", alias="JWT_ALG")
    JWT_EXPIRE_MINUTES: int = Field(default=60, alias="JWT_EXPIRE_MINUTES")
    
    # Postgres
    PG_DSN: str = Field(..., alias="PG_DSN")
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
settings = Settings()