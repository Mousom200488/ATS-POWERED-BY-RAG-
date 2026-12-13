
import os

TOKENIZER_MODEL = os.getenv(
    "TOKENIZER_MODEL",
    "Qwen/Qwen3-Embedding-0.6B"
)

TARGET_CHUNK_SIZE = int(
    os.getenv("TARGET_CHUNK_SIZE", "400")
)

CHUNK_OVERLAP = int(
    os.getenv("CHUNK_OVERLAP", "60")
)

MIN_CHUNK_SIZE = int(
    os.getenv("MIN_CHUNK_SIZE", "80")
)

MAX_CHUNK_SIZE = int(
    os.getenv("MAX_CHUNK_SIZE", "600")
)

SERVICE_HOST = os.getenv("SERVICE_HOST", "0.0.0.0")
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "8004"))
