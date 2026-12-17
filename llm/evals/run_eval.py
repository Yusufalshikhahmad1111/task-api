import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


API_URL = "http://127.0.0.1:8000/triage"
CASES_FILE = Path(__file__).with_name("cases.json")


def call_triage(message: str) -> dict:
    payload = json.dumps({"text": message}).encode("utf-8")

    request = Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=90) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)

    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API returned HTTP {exc.code}: {body}"
        ) from exc

    except (URLError, TimeoutError) as exc:
        raise RuntimeError(
            f"Could not reach the API: {exc}"
        ) from exc


def main() -> None:
    with CASES_FILE.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    if not isinstance(cases, list) or len(cases) != 8:
        raise ValueError("Expected exactly 8 evaluation cases.")

    passed = 0
    failures = []

    print("Starting triage evaluation...")
    print(f"Total cases: {len(cases)}")
    print("-" * 50)

    for index, case in enumerate(cases, start=1):
        expected = case["expected_category"]

        try:
            result = call_triage(case["text"])
            actual = result.get("category")

            if actual == expected:
                passed += 1
                print(
                    f"PASS [{index}/8] "
                    f"Expected: {expected} | Actual: {actual}"
                )
            else:
                failures.append({
                    "case": index,
                    "expected": expected,
                    "actual": actual,
                    "input": case["text"],
                })

                print(
                    f"FAIL [{index}/8] "
                    f"Expected: {expected} | Actual: {actual}"
                )

        except (RuntimeError, ValueError, KeyError) as exc:
            failures.append({
                "case": index,
                "expected": expected,
                "error": str(exc),
                "input": case.get("text"),
            })

            print(f"ERROR [{index}/8] {exc}")

    accuracy = (passed / len(cases)) * 100

    print("-" * 50)
    print(f"Evaluation result: {passed}/{len(cases)}")
    print(f"Category accuracy: {accuracy:.1f}%")

    if failures:
        print("\nFailed cases:")
        for failure in failures:
            print(json.dumps(failure, ensure_ascii=False, indent=2))
    else:
        print("\nAll evaluation cases passed!")

    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
