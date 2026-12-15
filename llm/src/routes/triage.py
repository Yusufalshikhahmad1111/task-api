import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from llm.src.llm.schema import SupportMessage, TriageResult


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE, override=True)


router = APIRouter()


@router.post(
    "/triage",
    response_model=TriageResult,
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

    if os.getenv("LLM_STUB") == "1":
        return TriageResult(
            category="other",
            urgency="low",
            confidence=0.1,
            reason="Stub response for local testing.",
        )

    raise HTTPException(
        status_code=503,
        detail="LLM integration is not enabled yet",
    )