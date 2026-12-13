from pathlib import Path

import requests


URL = "https://books.toscrape.com/"
CACHE_FILE = Path("cache/catalogue-page-1.html")
USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/Yusufalshikhahmad1111/task-api)"
TIMEOUT = 10


def fetch_catalogue_page() -> str:
    if CACHE_FILE.exists():
        content = CACHE_FILE.read_text(encoding="utf-8")
        print(f"CACHE HIT: {CACHE_FILE} ({len(content)} bytes)")
        return content

    headers = {
        "User-Agent": USER_AGENT,
    }

    print(f"FETCH: {URL}")

    response = requests.get(
        URL,
        headers=headers,
        timeout=TIMEOUT,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Fetch failed: HTTP {response.status_code}"
        )

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(response.text, encoding="utf-8")

    print(
        f"FETCHED: HTTP {response.status_code}, "
        f"{len(response.text)} bytes"
    )

    return response.text


if __name__ == "__main__":
    fetch_catalogue_page()