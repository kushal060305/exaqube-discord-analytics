from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str
    database_readonly_url: str
    llm_provider: str = "heuristic"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    max_tool_attempts: int = 3
    query_timeout_ms: int = 5000
    max_query_rows: int = 10000
    max_excel_rows: int = 50000
    max_pptx_slides: int = 20
    artifact_dir: Path = Path("artifacts")
    artifact_retention_hours: int = 24
    cors_origins: str = "http://localhost:5173"


settings = Settings()
