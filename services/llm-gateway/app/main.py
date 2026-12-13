
import logging
import httpx

from fastapi import FastAPI, HTTPException

from app.schemas import (
    GenerateRequest,
    GenerateResponse
)

from app.ollama_client import (
    generate_response,
    DEFAULT_MODEL,
    OLLAMA_URL,
    OllamaResponseError
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

logger = logging.getLogger("ats.llm_gateway")


app = FastAPI(
    title="ATS LLM Gateway",
    description="LLM inference gateway using Ollama and Qwen3",
    version="1.1.0"
)


@app.get("/health")
async def health():

    return {
        "status": "healthy",
        "service": "llm-gateway",
        "version": "1.1.0"
    }


@app.get("/ready")
async def readiness():

    try:

        async with httpx.AsyncClient(
            timeout=10
        ) as client:

            response = await client.get(
                f"{OLLAMA_URL.rstrip('/')}/api/tags"
            )

            response.raise_for_status()

            models = response.json().get(
                "models",
                []
            )

            model_available = any(
                item.get("name") == DEFAULT_MODEL
                for item in models
            )

            if not model_available:

                raise HTTPException(
                    status_code=503,
                    detail=(
                        f"Configured model "
                        f"{DEFAULT_MODEL} is unavailable"
                    )
                )

        return {
            "status": "ready",
            "service": "llm-gateway",
            "ollama": "connected",
            "model": DEFAULT_MODEL,
            "think": False
        }

    except httpx.HTTPError:

        raise HTTPException(
            status_code=503,
            detail="Ollama is unavailable"
        )


@app.post(
    "/generate",
    response_model=GenerateResponse
)
async def generate(
    payload: GenerateRequest
):

    try:

        logger.info(
            "Received generation request: model=%s, num_predict=%s",
            payload.model or DEFAULT_MODEL,
            payload.num_predict
        )

        result = await generate_response(
            system_prompt=payload.system_prompt,
            user_prompt=payload.user_prompt,
            model=payload.model,
            temperature=payload.temperature,
            top_p=payload.top_p,
            num_predict=payload.num_predict
        )

        return {
            "status": "success",
            **result
        }

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except OllamaResponseError as exc:

        logger.error(
            "Ollama response error: %s",
            str(exc)
        )

        raise HTTPException(
            status_code=502,
            detail=str(exc)
        )

    except httpx.TimeoutException:

        logger.error(
            "Ollama inference timed out"
        )

        raise HTTPException(
            status_code=504,
            detail="LLM inference timed out"
        )

    except httpx.HTTPStatusError as exc:

        logger.error(
            "Ollama HTTP error: status=%s",
            exc.response.status_code
        )

        raise HTTPException(
            status_code=502,
            detail=(
                f"Ollama returned HTTP "
                f"{exc.response.status_code}"
            )
        )

    except httpx.HTTPError:

        logger.exception(
            "Communication with Ollama failed"
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to communicate with Ollama"
        )

    except Exception:

        logger.exception(
            "Unexpected LLM Gateway error"
        )

        raise HTTPException(
            status_code=500,
            detail="Internal LLM Gateway error"
        )
