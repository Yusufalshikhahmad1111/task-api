import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from openai import OpenAI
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

router = APIRouter()


def load_prompt() -> str:
    return PROMPT_FILE.read_text(encoding="utf-8")


def get_client() -> OpenAI:
    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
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


def call_model(
    client: OpenAI,
    prompt: str,
    user_content: str,
) -> str:
    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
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

    return response.choices[0].message.content or ""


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

    if os.getenv("LLM_ENABLED", "true").lower() != "true":
        raise HTTPException(
            status_code=503,
            detail="LLM integration is disabled",
        )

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

    raw_output = call_model(
        client=client,
        prompt=prompt,
        user_content=user_content,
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

        repaired_output = call_model(
            client=client,
            prompt=prompt,
            user_content=repair_message,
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