from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Personal Knowledge AI"
    
    # LLM Settings
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    GOOGLE_API_KEY: str | None = None
    USE_LOCAL_LLM: bool = False
    LLM_PROVIDER: str = "openai" # "openai", "anthropic", "gemini", "local"
    
    # DB Settings
    SQLITE_URL: str = "sqlite:///C:/Users/shrey/OneDrive/Desktop/Personal Knowledge AI/data/personal_kh.db"
    CHROMA_PERSIST_DIR: str = "./data/chroma_db"
    
    # ─── Security Settings ────────────────────────────────────────────────────────
    SECRET_KEY: str = "72f10b7d3f9e4a8c5b2a1d8e6f0c9b3a72f10b7d3f9e4a8c" # Production Key
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 Days for research sessions

    class Config:
        env_file = ".env"

settings = Settings()
