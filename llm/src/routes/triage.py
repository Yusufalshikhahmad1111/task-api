
import json
import os
import random
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from openai import (
    APIStatusError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)
from pydantic import ValidationError

from llm.src.llm.parser import parse_and_validate
from llm.src.llm.schema import SupportMessage, TriageResult


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE, override=True)

PROMPT_FILE = (
    Path(__file__).resolve().parents[2]
    / "prompts"
    / "triage-v1.md"
)

LOG_FILE = (
    Path(__file__).resolve().parents[2]
    / "logs"
    / "quarantine.jsonl"
)

CALL_LOG_FILE = (
    Path(__file__).resolve().parents[2]
    / "logs"
    / "llm_calls.jsonl"
)

router = APIRouter()


def load_prompt() -> str:
    return PROMPT_FILE.read_text(encoding="utf-8")


def get_client() -> OpenAI:
    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
        timeout=30.0,
        max_retries=0,
    )


def quarantine(
    payload: SupportMessage,
    raw_output: str,
    error: str,
) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "input": payload.model_dump(),
        "raw_model_output": raw_output,
        "error": error,
        "prompt_version": "triage-v1",
    }

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def log_model_call(
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
    duration_ms: float,
    repair: bool,
    attempt: int,
    status: str,
    error_type: str | None = None,
) -> None:
    CALL_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt_version": "triage-v1",
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "duration_ms": round(duration_ms, 2),
        "repair": repair,
        "attempt": attempt,
        "status": status,
    }

    if error_type:
        record["error_type"] = error_type

    with CALL_LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def get_retry_after(exc: RateLimitError) -> float | None:
    value = exc.response.headers.get("retry-after")

    if not value:
        return None

    try:
        return max(0.0, float(value))

    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)

            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)

            remaining = retry_at - datetime.now(timezone.utc)

            return max(0.0, remaining.total_seconds())

        except (TypeError, ValueError, OverflowError):
            return None


def call_model(
    client: OpenAI,
    prompt: str,
    user_content: str,
    repair: bool = False,
) -> str:
    max_attempts = 4
    model = os.environ["LLM_MODEL"]

    for attempt in range(max_attempts):
        started = time.perf_counter()

        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": prompt,
                    },
                    {
                        "role": "user",
                        "content": user_content,
                    },
                ],
                temperature=0.2,
            )

            duration_ms = (
                time.perf_counter() - started
            ) * 1000

            usage = response.usage

            log_model_call(
                model=model,
                input_tokens=(
                    getattr(usage, "prompt_tokens", None)
                    if usage else None
                ),
                output_tokens=(
                    getattr(usage, "completion_tokens", None)
                    if usage else None
                ),
                duration_ms=duration_ms,
                repair=repair,
                attempt=attempt + 1,
                status="success",
            )

            return response.choices[0].message.content or ""

        except APITimeoutError as exc:
            duration_ms = (
                time.perf_counter() - started
            ) * 1000

            log_model_call(
                model, None, None, duration_ms,
                repair, attempt + 1, "timeout",
                type(exc).__name__,
            )

            if attempt == max_attempts - 1:
                raise HTTPException(
                    status_code=504,
                    detail="LLM provider request timed out after retries.",
                ) from exc

            delay = (2 ** attempt) + random.uniform(0, 0.5)
            time.sleep(delay)

        except RateLimitError as exc:
            duration_ms = (
                time.perf_counter() - started
            ) * 1000

            log_model_call(
                model, None, None, duration_ms,
                repair, attempt + 1, "rate_limited",
                type(exc).__name__,
            )

            if attempt == max_attempts - 1:
                raise HTTPException(
                    status_code=503,
                    detail="LLM provider rate limit exceeded after retries.",
                ) from exc

            delay = get_retry_after(exc)

            if delay is None:
                delay = (2 ** attempt) + random.uniform(0, 0.5)

            time.sleep(delay)

        except APIStatusError as exc:
            duration_ms = (
                time.perf_counter() - started
            ) * 1000

            log_model_call(
                model, None, None, duration_ms,
                repair, attempt + 1,
                f"http_{exc.status_code}",
                type(exc).__name__,
            )

            # Never retry 400, 401, 403, or other 4xx errors.
            if not 500 <= exc.status_code <= 599:
                raise HTTPException(
                    status_code=502,
                    detail=(
                        "LLM provider rejected the request "
                        f"(HTTP {exc.status_code})."
                    ),
                ) from exc

            if attempt == max_attempts - 1:
                raise HTTPException(
                    status_code=502,
                    detail=(
                        f"LLM provider returned HTTP "
                        f"{exc.status_code} after retries."
                    ),
                ) from exc

            delay = (2 ** attempt) + random.uniform(0, 0.5)
            time.sleep(delay)

        except Exception as exc:
            duration_ms = (
                time.perf_counter() - started
            ) * 1000

            log_model_call(
                model, None, None, duration_ms,
                repair, attempt + 1, "error",
                type(exc).__name__,
            )

            raise

    raise HTTPException(
        status_code=502,
        detail="LLM provider request failed.",
    )


@router.post(
    "/triage",
    response_model=TriageResult,
    tags=["LLM"],
    summary="Classify a support message",
)
def triage(payload: dict) -> TriageResult:
    try:
        request = SupportMessage.model_validate(payload)

    except ValidationError as exc:
        error = exc.errors()[0]
        location = error.get("loc", ())
        field = ".".join(str(part) for part in location)

        raise HTTPException(
            status_code=400,
            detail={
                "field": field,
                "message": error["msg"],
            },
        )

    # Kill switch: skip the model call entirely.
    if os.getenv("LLM_ENABLED", "true").lower() != "true":
        raise HTTPException(
            status_code=503,
            detail="LLM integration is disabled",
        )

    # Local stub mode.
    if os.getenv("LLM_STUB") == "1":
        return TriageResult(
            category="other",
            urgency="low",
            confidence=0.1,
            reason="Stub response for local testing.",
        )

    prompt = load_prompt()
    client = get_client()

    user_content = request.model_dump_json()

    # First model call.
    raw_output = call_model(
        client=client,
        prompt=prompt,
        user_content=user_content,
        repair=False,
    )

    try:
        return parse_and_validate(raw_output)

    except (ValueError, ValidationError) as first_error:
        repair_message = (
            f"{user_content}\n\n"
            f"Broken model output:\n{raw_output}\n\n"
            f"Validation error:\n{first_error}\n\n"
            "Your previous answer was rejected for this reason. "
            "Return only corrected JSON matching the schema."
        )

        # Exactly one validation-repair call.
        repaired_output = call_model(
            client=client,
            prompt=prompt,
            user_content=repair_message,
            repair=True,
        )

        try:
            return parse_and_validate(repaired_output)

        except (ValueError, ValidationError) as second_error:
            quarantine(
                payload=request,
                raw_output=repaired_output,
                error=str(second_error),
            )

            raise HTTPException(
                status_code=422,
                detail=(
                    "Model output could not be validated "
                    "after one repair attempt."
                ),
            )
