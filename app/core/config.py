import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "Sistema Biométrico Carcelario")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "TU_LLAVE_SECRETA_SUPER_SEGURA")
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    
    # Seguridad JWT
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))

    class Config:
        case_sensitive = True

settings = Settings()