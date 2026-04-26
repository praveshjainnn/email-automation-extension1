from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Gemini AI
    GEMINI_API_KEY: str = ""

    # Google OAuth2
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"

    # JWT
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_A_LONG_RANDOM_STRING"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # Database
    DATABASE_URL: str = "sqlite:///./institutional_comms.db"

    # App
    APP_ENV: str = "development"
    INSTITUTION_NAME: str = "My Institution"
    MEDIATOR_EMAIL: str = "mediator@institution.edu"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
