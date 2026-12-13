import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, ConfigDict, HttpUrl


BASE_URL = "https://books.toscrape.com/"
CACHE_DIR = Path("cache")
OUTPUT_DIR = Path("output")

USER_AGENT = (
    "FlyRankInternship-A9/1.0 "
    "(+https://github.com/Yusufalshikhahmad1111/task-api)"
)

TIMEOUT = 10
REQUEST_DELAY = 0.5
RETRY_DELAY = 1.0

# Used only to prove Stage 5 failure handling.
TEST_BROKEN_URL = (
    "https://books.toscrape.com/this-page-does-not-exist.html"
)


def new_stats() -> dict:
    return {
        "pages_fetched": 0,
        "cache_hits": 0,
        "failed_pages": 0,
    }


class BookRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    product_url: HttpUrl
    price_text: str
    price_gbp: float
    availability_text: str
    rating_text: str
    description: str | None
    source_page: HttpUrl
    fetched_at: str


def fetch_with_retry(url: str) -> requests.Response:
    """
    Fetch once, then retry exactly once for timeout or HTTP 5xx.

    403 and 404 are not retried.
    """
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=TIMEOUT,
        )
    except requests.Timeout:
        print(f"TIMEOUT: {url} -> retrying once")
        sleep(RETRY_DELAY)

        return requests.get(
            url,
            headers=headers,
            timeout=TIMEOUT,
        )

    if 500 <= response.status_code <= 599:
        print(
            f"SERVER ERROR: HTTP {response.status_code} "
            f"{url} -> retrying once"
        )
        sleep(RETRY_DELAY)

        return requests.get(
            url,
            headers=headers,
            timeout=TIMEOUT,
        )

    return response


def fetch_page(
    url: str,
    cache_file: Path,
    stats: dict,
) -> tuple[str, bool]:
    """
    Fetch a page from the network or return the cached copy.

    Returns:
        (html, from_cache)
    """
    if cache_file.exists():
        content = cache_file.read_text(encoding="utf-8")
        stats["cache_hits"] += 1
        print(f"CACHE HIT: {cache_file} ({len(content)} bytes)")
        return content, True

    print(f"FETCH: {url}")

    response = fetch_with_retry(url)

    if response.status_code != 200:
        raise RuntimeError(
            f"Fetch failed: HTTP {response.status_code} for {url}"
        )

    stats["pages_fetched"] += 1

    response.encoding = "utf-8"
    content = response.text

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(content, encoding="utf-8")

    print(
        f"FETCHED: HTTP {response.status_code}, "
        f"{len(content)} bytes"
    )

    return content, False


def discover_books(stats: dict) -> list[dict]:
    """Discover book URLs from the first three catalogue pages."""
    current_url = BASE_URL
    catalogue_pages = 0
    discovered_urls = []

    while catalogue_pages < 3:
        page_number = catalogue_pages + 1
        cache_file = CACHE_DIR / f"catalogue-page-{page_number}.html"

        html, from_cache = fetch_page(
            current_url,
            cache_file,
            stats,
        )
        soup = BeautifulSoup(html, "html.parser")

        catalogue_pages += 1

        for link in soup.select("article.product_pod h3 a"):
            href = link.get("href")

            if not href:
                continue

            absolute_url = urljoin(current_url, href)

            discovered_urls.append(
                {
                    "product_url": absolute_url,
                    "source_page": current_url,
                }
            )

        if catalogue_pages == 3:
            break

        next_link = soup.select_one("li.next a")

        if not next_link:
            raise RuntimeError(
                f"Next page link not found on catalogue page "
                f"{catalogue_pages}"
            )

        next_href = next_link.get("href")

        if not next_href:
            raise RuntimeError(
                f"Next page href missing on catalogue page "
                f"{catalogue_pages}"
            )

        current_url = urljoin(current_url, next_href)

        if not from_cache:
            sleep(REQUEST_DELAY)

    unique_books = {}

    for item in discovered_urls:
        unique_books[item["product_url"]] = item

    print(f"catalogue_pages={catalogue_pages}")
    print(f"discovered={len(discovered_urls)}")
    print(f"unique_urls={len(unique_books)}")

    return list(unique_books.values())


def fetch_book_page(
    product_url: str,
    index: int,
    stats: dict,
) -> tuple[str, bool]:
    """Fetch and cache one book detail page."""
    cache_file = CACHE_DIR / f"book-{index:03d}.html"

    return fetch_page(
        product_url,
        cache_file,
        stats,
    )


def extract_book(
    html: str,
    product_url: str,
    source_page: str,
) -> dict:
    """Extract the eight required raw fields from one book page."""
    soup = BeautifulSoup(html, "html.parser")

    product_main = soup.select_one("div.product_main")

    if not product_main:
        raise ValueError("product_main section not found")

    title_element = product_main.select_one("h1")
    price_element = product_main.select_one("p.price_color")
    availability_element = product_main.select_one(
        "p.instock.availability"
    )
    rating_element = product_main.select_one("p.star-rating")

    if not title_element:
        raise ValueError("title not found")

    if not price_element:
        raise ValueError("price not found")

    if not availability_element:
        raise ValueError("availability not found")

    if not rating_element:
        raise ValueError("rating not found")

    description = None
    description_header = soup.select_one("#product_description")

    if description_header:
        description_element = description_header.find_next_sibling("p")

        if description_element:
            description = description_element.get_text(
                " ",
                strip=True,
            )

    rating_classes = rating_element.get("class", [])

    if len(rating_classes) < 2:
        raise ValueError("rating value not found")

    fetched_at = datetime.now(timezone.utc).isoformat()

    return {
        "title": title_element.get_text(" ", strip=True),
        "product_url": product_url,
        "price_text": price_element.get_text(" ", strip=True),
        "availability_text": availability_element.get_text(
            " ",
            strip=True,
        ),
        "rating_text": rating_classes[1],
        "description": description,
        "source_page": source_page,
        "fetched_at": fetched_at,
    }


def normalize_price(price_text: str) -> float:
    """Convert text such as '£51.77' into a real number."""
    match = re.search(r"[\d,]+(?:\.\d+)?", price_text)

    if not match:
        raise ValueError(f"Invalid price: {price_text!r}")

    return float(match.group().replace(",", ""))


def validate_records(
    records: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Normalize and validate every scraped record."""
    valid_records = []
    errors = []

    for record in records:
        try:
            normalized_record = {
                **record,
                "price_gbp": normalize_price(
                    record["price_text"]
                ),
            }

            validated = BookRecord.model_validate(
                normalized_record
            )

            valid_records.append(
                validated.model_dump(mode="json")
            )

        except Exception as exc:
            errors.append(
                {
                    "record": record,
                    "reason": str(exc),
                }
            )

    return valid_records, errors


def save_json(path: Path, data) -> None:
    """Write JSON data to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def extract_all_books(stats: dict) -> list[dict]:
    """Fetch and extract all discovered book detail pages."""
    books = discover_books(stats)


    records = []

    for index, book in enumerate(books, start=1):
        print(
            f"\n[{index}/{len(books)}] "
            f"{book['product_url']}"
        )

        try:
            html, from_cache = fetch_book_page(
                book["product_url"],
                index,
                stats,
            )

            record = extract_book(
                html=html,
                product_url=book["product_url"],
                source_page=book["source_page"],
            )

            records.append(record)

            if not from_cache and index < len(books):
                sleep(REQUEST_DELAY)

        except Exception as exc:
            stats["failed_pages"] += 1

            print(
                f"FAILED: {book['product_url']} -> {exc}"
            )

    print(f"\ndetail_pages={len(records)}")

    if records:
        print("\nFIRST RAW RECORD:")
        print(records[0])

    return records


def main() -> None:
    """Run the complete scraping pipeline and write a run report."""
    start_time = datetime.now(timezone.utc)
    start_perf = time.perf_counter()

    stats = new_stats()

    records = extract_all_books(stats)

    valid_records, errors = validate_records(records)

    save_json(
        OUTPUT_DIR / "books.json",
        valid_records,
    )

    save_json(
        OUTPUT_DIR / "errors.json",
        errors,
    )

    duration_seconds = time.perf_counter() - start_perf

    report = {
        "started_at": start_time.isoformat(),
        "duration_seconds": round(duration_seconds, 3),
        "pages_fetched": stats["pages_fetched"],
        "cache_hits": stats["cache_hits"],
        "valid_records": len(valid_records),
        "invalid_records": len(errors),
        "failed_pages": stats["failed_pages"],
    }

    save_json(
        OUTPUT_DIR / "run-report.json",
        report,
    )

    print(f"valid_records={len(valid_records)}")
    print(f"invalid_records={len(errors)}")
    print("\nRUN REPORT:")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
