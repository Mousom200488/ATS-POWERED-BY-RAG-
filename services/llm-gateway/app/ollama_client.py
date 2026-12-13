
import os
import logging
import httpx

logger = logging.getLogger("ats.llm_gateway")


OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://host.docker.internal:11434"
)

DEFAULT_MODEL = os.getenv(
    "LLM_MODEL",
    "qwen3:4b"
)

OLLAMA_TIMEOUT = float(
    os.getenv("OLLAMA_TIMEOUT_SECONDS", "300")
)

DEFAULT_NUM_PREDICT = int(
    os.getenv("LLM_NUM_PREDICT", "2048")
)

DEFAULT_TEMPERATURE = float(
    os.getenv("LLM_TEMPERATURE", "0.2")
)

DEFAULT_TOP_P = float(
    os.getenv("LLM_TOP_P", "0.9")
)


class OllamaResponseError(Exception):
    """Raised when Ollama returns an invalid or empty response."""


async def generate_response(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = DEFAULT_TEMPERATURE,
    top_p: float = DEFAULT_TOP_P,
    num_predict: int = DEFAULT_NUM_PREDICT
) -> dict:

    selected_model = model or DEFAULT_MODEL

    # Only permit the configured model.
    if selected_model != DEFAULT_MODEL:
        raise ValueError(
            "Requested model is not permitted"
        )

    # Validate generation parameters.
    if num_predict < 1 or num_predict > 4096:
        raise ValueError(
            "num_predict must be between 1 and 4096"
        )

    if not 0.0 <= temperature <= 2.0:
        raise ValueError(
            "Temperature must be between 0 and 2"
        )

    if not 0.0 < top_p <= 1.0:
        raise ValueError(
            "top_p must be greater than 0 and at most 1"
        )

    payload = {
        "model": selected_model,

        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],

        # Disable Qwen3 reasoning mode.
        "think": False,

        # Return one complete response.
        "stream": False,

        # Constrain output to a machine-parseable final answer.
        "format": "json",

        "options": {
            "temperature": temperature,
            "top_p": top_p,
            "num_predict": num_predict
        }
    }

    timeout = httpx.Timeout(
        OLLAMA_TIMEOUT,
        connect=10.0
    )

    logger.info(
        "Starting LLM generation: model=%s, num_predict=%s, think=false",
        selected_model,
        num_predict
    )

    async with httpx.AsyncClient(
        timeout=timeout
    ) as client:

        response = await client.post(
            f"{OLLAMA_URL.rstrip('/')}/api/chat",
            json=payload
        )

        response.raise_for_status()

        try:
            result = response.json()
        except ValueError as exc:
            raise OllamaResponseError(
                "Ollama returned invalid JSON"
            ) from exc

    if not isinstance(result, dict):
        raise OllamaResponseError(
            "Ollama returned an unexpected response format"
        )

    if result.get("error"):
        raise OllamaResponseError(
            f"Ollama inference failed: {result['error']}"
        )

    message = result.get("message") or {}

    if not isinstance(message, dict):
        raise OllamaResponseError(
            "Ollama returned an invalid message structure"
        )

    generated_text = message.get("content")

    if not isinstance(generated_text, str) or not generated_text.strip():
        logger.error(
            "Ollama returned empty final content. "
            "Model=%s, done_reason=%s, eval_count=%s",
            result.get("model", selected_model),
            result.get("done_reason"),
            result.get("eval_count")
        )

        raise OllamaResponseError(
            "Ollama returned an empty final response. "
            "Check model generation and reasoning configuration."
        )

    logger.info(
        "LLM generation completed: model=%s, prompt_tokens=%s, "
        "completion_tokens=%s, duration_ns=%s",
        result.get("model", selected_model),
        result.get("prompt_eval_count"),
        result.get("eval_count"),
        result.get("total_duration")
    )

    return {
        "model": result.get(
            "model",
            selected_model
        ),

        "response": generated_text.strip(),

        "prompt_tokens": result.get(
            "prompt_eval_count"
        ),

        "completion_tokens": result.get(
            "eval_count"
        ),

        "total_duration_ns": result.get(
            "total_duration"
        )
    }
