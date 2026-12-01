from pydantic_settings import BaseSettings
import os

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
    
    def validate_llm_config(self):
        """
        Validates LLM configuration at startup to prevent silent failures.
        Raises ValueError with clear error messages if config is invalid.
        """
        placeholder_values = ["your_real_openai_key_here", "your_openai_key_here", "sk-", ""]
        
        provider = self.LLM_PROVIDER.lower()
        
        if provider == "openai":
            if not self.OPENAI_API_KEY:
                raise ValueError(
                    "❌ CRITICAL: OPENAI_API_KEY is missing!\n"
                    "Set it in .env file or as an environment variable before starting the server.\n"
                    "Example: OPENAI_API_KEY=sk-...your-key-here..."
                )
            if any(self.OPENAI_API_KEY.strip() == p for p in placeholder_values):
                raise ValueError(
                    "❌ CRITICAL: OPENAI_API_KEY is still set to placeholder value!\n"
                    f"Current value: {self.OPENAI_API_KEY}\n"
                    "Replace it with your real OpenAI API key in .env or set environment variable.\n"
                    "Get a key from: https://platform.openai.com/account/api-keys"
                )
        
        elif provider == "gemini":
            if not self.GOOGLE_API_KEY:
                raise ValueError(
                    "❌ CRITICAL: GOOGLE_API_KEY is missing for Gemini!\n"
                    "Set it in .env file or as an environment variable before starting the server."
                )
            if self.GOOGLE_API_KEY.strip().startswith("AIzaSy"):
                print(f"⚠️ WARNING: Using demo GOOGLE_API_KEY. Consider using your own for production.")
        
        elif provider == "anthropic":
            if not self.ANTHROPIC_API_KEY:
                raise ValueError(
                    "❌ CRITICAL: ANTHROPIC_API_KEY is missing for Claude!\n"
                    "Set it in .env file or as an environment variable before starting the server."
                )

settings = Settings()
