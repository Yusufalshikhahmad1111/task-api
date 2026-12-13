from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://books.toscrape.com/"
CACHE_DIR = Path("cache")
USER_AGENT = (
    "FlyRankInternship-A9/1.0 "
    "(+https://github.com/Yusufalshikhahmad1111/task-api)"
)
TIMEOUT = 10
REQUEST_DELAY = 0.5


def fetch_page(url: str, cache_file: Path) -> tuple[str, bool]:
    if cache_file.exists():
        content = cache_file.read_text(encoding="utf-8")
        print(f"CACHE HIT: {cache_file} ({len(content)} bytes)")
        return content, True

    print(f"FETCH: {url}")

    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Fetch failed: HTTP {response.status_code} for {url}"
        )

    response.encoding = "utf-8"
    content = response.text

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(content, encoding="utf-8")

    print(f"FETCHED: HTTP {response.status_code}, {len(content)} bytes")

    return content, False


def discover_books() -> list[dict]:
    current_url = BASE_URL
    catalogue_pages = 0
    discovered_urls = []

    while catalogue_pages < 3:
        page_number = catalogue_pages + 1
        cache_file = CACHE_DIR / f"catalogue-page-{page_number}.html"

        html, from_cache = fetch_page(current_url, cache_file)
        soup = BeautifulSoup(html, "html.parser")

        catalogue_pages += 1

        for link in soup.select("article.product_pod h3 a"):
            href = link.get("href")

            if href:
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
                f"Next page link not found on catalogue page {catalogue_pages}"
            )

        next_href = next_link.get("href")

        current_url = urljoin(current_url, next_href)

        if not from_cache:
            sleep(REQUEST_DELAY)

    unique = {}
    for item in discovered_urls:
        unique[item["product_url"]] = item

    print(f"catalogue_pages={catalogue_pages}")
    print(f"discovered={len(discovered_urls)}")
    print(f"unique_urls={len(unique)}")

    return list(unique.values())


def fetch_book_page(product_url: str, index: int) -> tuple[str, bool]:
    cache_file = CACHE_DIR / f"book-{index:03d}.html"

    return fetch_page(product_url, cache_file)


def extract_book(
    html: str,
    product_url: str,
    source_page: str,
) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    product_main = soup.select_one("div.product_main")

    if not product_main:
        raise ValueError("product_main section not found")

    title_element = product_main.select_one("h1")
    price_element = product_main.select_one("p.price_color")
    availability_element = product_main.select_one("p.instock.availability")
    rating_element = product_main.select_one("p.star-rating")

    if not title_element:
        raise ValueError("title not found")

    if not price_element:
        raise ValueError("price not found")

    if not availability_element:
        raise ValueError("availability not found")

    if not rating_element:
        raise ValueError("rating not found")

    description_header = soup.select_one("#product_description")
    description = None

    if description_header:
        description_element = description_header.find_next_sibling("p")
        if description_element:
            description = description_element.get_text(
                " ",
                strip=True,
            )

    fetched_at = datetime.now(timezone.utc).isoformat()

    return {
        "title": title_element.get_text(" ", strip=True),
        "product_url": product_url,
        "price_text": price_element.get_text(" ", strip=True),
        "availability_text": availability_element.get_text(" ", strip=True),
        "rating_text": rating_element.get("class", ["", ""])[1],
        "description": description,
        "source_page": source_page,
        "fetched_at": fetched_at,
    }


def extract_all_books() -> list[dict]:
    books = discover_books()
    records = []

    for index, book in enumerate(books, start=1):
        print(f"\n[{index}/60] {book['product_url']}")

        try:
            html, from_cache = fetch_book_page(
                book["product_url"],
                index,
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
            print(f"FAILED: {book['product_url']} -> {exc}")

    print(f"\ndetail_pages={len(records)}")

    if records:
        print("\nFIRST RAW RECORD:")
        print(records[0])

    return records


if __name__ == "__main__":
    extract_all_books()