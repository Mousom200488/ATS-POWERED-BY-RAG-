
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application
    APP_NAME: str = "ATS RAG Backend"
    APP_VERSION: str = "2.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # PostgreSQL
    DATABASE_URL: str

    # Microservice URLs
    DOCUMENT_PARSER_URL: str = "http://document-parser:8003"
    CHUNKING_SERVICE_URL: str = "http://chunking-engine:8004"
    EMBEDDING_SERVICE_URL: str = "http://embedding-service:8005"
    RETRIEVAL_SERVICE_URL: str = "http://retrieval-service:8006"
    CONTEXT_BUILDER_URL: str = "http://context-builder:8007"
    LLM_GATEWAY_URL: str = "http://llm-gateway:8008"
    GROUNDING_VALIDATOR_URL: str = "http://grounding-validator:8009"

    # Ollama
    OLLAMA_BASE_URL: str = "http://host.docker.internal:11434"
    EMBEDDING_MODEL: str = "qwen3-embedding:0.6b"
    LLM_MODEL: str = "qwen3:4b"
    EMBEDDING_DIMENSION: int = 1024

    # Resume upload
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_RESUME_EXTENSIONS: list[str] = ["pdf", "docx"]

    # HTTP configuration
    HTTP_TIMEOUT_SECONDS: int = 180
    HTTP_CONNECT_TIMEOUT_SECONDS: int = 10
    MAX_HTTP_RETRIES: int = 3

    # RAG configuration
    INITIAL_RETRIEVAL_TOP_K: int = 50
    INITIAL_RETRIEVAL_CANDIDATE_LIMIT: int = 100
    FINAL_CONTEXT_TOP_K: int = 5
    GLOBAL_SEARCH_TOP_K: int = 200
    GLOBAL_SEARCH_CANDIDATE_LIMIT: int = 200
    GLOBAL_SEARCH_MAX_CANDIDATES: int = 5
    EVIDENCE_PER_CANDIDATE: int = 3
    CONTEXT_MAX_TOKENS: int = 3000
    GENERATION_TEMPERATURE: float = 0.1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )


settings = Settings()
