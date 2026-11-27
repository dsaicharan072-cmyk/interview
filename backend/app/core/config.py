from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Core Application Settings
    PROJECT_NAME: str = "AI Interview Platform"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database Connection
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./test.db",
        description="SQLAlchemy Database URL (Postgres or SQLite)",
    )

    # Security & Keys
    SECRET_KEY: str = Field(
        default="development-secret-key-change-in-production-min-32-chars-long!",
        description="Key used for cryptographic signatures and CSRF",
    )
    JWT_ACCESS_MINUTES: int = 120
    JWT_REFRESH_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"

    # Cookie & CORS
    COOKIE_DOMAIN: Optional[str] = None
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    # Mock Mode (runs without external API keys or GPU)
    MOCK_PROVIDERS: bool = True

    # LLM Keys & Models
    GEMINI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    OPENROUTER_API_KEY: Optional[str] = None

    GEMINI_MODEL_FAST: str = "gemini-1.5-flash"
    GEMINI_MODEL_STRONG: str = "gemini-1.5-pro"
    GROQ_MODEL_FAST: str = "llama-3.1-8b-instant"
    GROQ_MODEL_STRONG: str = "llama-3.3-70b-versatile"
    OPENROUTER_MODEL_FAST: str = "meta-llama/llama-3-8b-instruct:free"
    OPENROUTER_MODEL_STRONG: str = "meta-llama/llama-3.3-70b-instruct:free"

    # Speech-to-Text (STT)
    STT_PROVIDER: str = "groq"
    STT_MODEL: str = "whisper-large-v3"

    # Text-to-Speech (TTS)
    TTS_PROVIDER: str = "cloned"
    TTS_URL: str = "http://localhost:5002"
    VOICE_PACK_DIR: str = "voice/pack"
    VOICE_REFERENCE_DIR: str = "voice/reference"
    TTS_LATENCY_BUDGET_MS: int = 1500
    TTS_CACHE_MAX_ITEMS: int = 1000
    TTS_MODEL_VERSION: str = "f5-tts-v1-mit"

    # Sandbox Execution
    EXECUTION_PROVIDER: str = "judge0"
    JUDGE0_URL: str = "http://localhost:2358"
    JUDGE0_AUTH_TOKEN: Optional[str] = None

    # Storage
    STORAGE_BACKEND: str = "local"
    UPLOAD_DIR: str = "uploads"
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SUPABASE_BUCKET: str = "student-photos"

    # Validation & Business Rules
    USN_REGEX: str = r"^[0-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}$"
    MAX_CONCURRENT_INTERVIEWS: int = 10
    INTERVIEW_SAFETY_CAP_MINUTES: int = 45
    MAX_LLM_CALLS_PER_SESSION: int = 45

    # Decision Thresholds
    INTERPRETER_CONF_PROCEED: float = 0.75
    INTERPRETER_CONF_CLARIFY: float = 0.45
    MAX_CLARIFICATIONS_PER_QUESTION: int = 2

    # Persona & Privacy
    INTERVIEWER_NAME: str = "Aria"
    TRANSCRIPT_RETENTION_DAYS: int = 0

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v


settings = Settings()
