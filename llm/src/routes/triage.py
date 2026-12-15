import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from openai import OpenAI
from pydantic import ValidationError

from llm.src.llm.schema import SupportMessage


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE, override=True)

PROMPT_FILE = (
    Path(__file__).resolve().parents[2]
    / "prompts"
    / "triage-v1.md"
)

router = APIRouter()


def load_prompt() -> str:
    return PROMPT_FILE.read_text(encoding="utf-8")


def get_client() -> OpenAI:
    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
    )


@router.post(
    "/triage",
    tags=["LLM"],
    summary="Classify a support message",
)
def triage(payload: dict):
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
        return {
            "raw_model_output": (
                '{"category":"other",'
                '"urgency":"low",'
                '"confidence":0.1,'
                '"reason":"Stub response for local testing."}'
            )
        }

    prompt = load_prompt()

    client = get_client()

    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        messages=[
            {
                "role": "system",
                "content": prompt,
            },
            {
                "role": "user",
                "content": request.model_dump_json(),
            },
        ],
        temperature=0.2,
    )

    raw_output = response.choices[0].message.content or ""

    return {
        "raw_model_output": raw_output,
    }