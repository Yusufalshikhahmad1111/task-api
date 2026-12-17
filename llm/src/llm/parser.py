import json
import re

from pydantic import ValidationError

from llm.src.llm.schema import TriageResult


def parse_and_validate(raw_output: str) -> TriageResult:
    cleaned = raw_output.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    start = cleaned.find("{")
    if start == -1:
        raise ValueError("No JSON object found in model output")

    decoder = json.JSONDecoder()
    parsed, _ = decoder.raw_decode(cleaned[start:])

    try:
        return TriageResult.model_validate(parsed)
    except ValidationError:
        raise