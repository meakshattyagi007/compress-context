import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "ContextCompress"
    API_V1_STR: str = "/api/v1"
    VERSION: str = "1.0.0"

    # Tokenizer settings
    # Default model is gpt-4o, using o200k_base encoding
    DEFAULT_MODEL: str = "gpt-4o"
    
    # Cost saved estimation settings (USD per token)
    # GPT-4o input cost: $5.00 per 1M tokens = $0.000005 per token
    DEFAULT_INPUT_TOKEN_COST: float = 0.000005

    # CORS settings
    ALLOWED_ORIGINS: list[str] = ["*"]

    model_config = SettingsConfigDict(case_sensitive=True)

settings = Settings()
