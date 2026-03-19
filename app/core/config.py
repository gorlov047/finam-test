import os
from pydantic import BaseModel


class Settings(BaseModel):
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    STREAMLIT_PORT: int = 8501
    DATA_PATH: str = "df.csv"
    SQLITE_PATH: str = "app.db"
    LLM_PROVIDER: str = "none"
    LLM_API_KEY: str | None = None


def get_settings() -> Settings:
    return Settings(
        APP_HOST=os.getenv("APP_HOST", "0.0.0.0"),
        APP_PORT=int(os.getenv("APP_PORT", "8000")),
        STREAMLIT_PORT=int(os.getenv("STREAMLIT_PORT", "8501")),
        DATA_PATH=os.getenv("DATA_PATH", "df.csv"),
        SQLITE_PATH=os.getenv("SQLITE_PATH", "app.db"),
        LLM_PROVIDER=os.getenv("LLM_PROVIDER", "none"),
        LLM_API_KEY=os.getenv("LLM_API_KEY") or None,
    )


settings = get_settings()
