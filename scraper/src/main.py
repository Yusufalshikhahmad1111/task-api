from pathlib import Path
from time import sleep

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


BASE_URL = "https://books.toscrape.com/"
FIRST_PAGE = BASE_URL
CACHE_DIR = Path("cache")
USER_AGENT = "FlyRankInternship-A9/1.0 (+https://github.com/Yusufalshikhahmad1111/task-api)"
TIMEOUT = 10
REQUEST_DELAY = 0.5


def fetch_page(url: str, cache_file: Path) -> str:
    if cache_file.exists():
        content = cache_file.read_text(encoding="utf-8")
        print(f"CACHE HIT: {cache_file} ({len(content)} bytes)")
        return content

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

    content = response.text

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(content, encoding="utf-8")

    print(f"FETCHED: HTTP {response.status_code}, {len(content)} bytes")

    return content


def discover_books():
    current_url = FIRST_PAGE
    catalogue_pages = 0
    discovered_urls = []

    while catalogue_pages < 3:
        cache_file = CACHE_DIR / f"catalogue-page-{catalogue_pages + 1}.html"

        html = fetch_page(current_url, cache_file)
        soup = BeautifulSoup(html, "html.parser")

        catalogue_pages += 1

        for link in soup.select("article.product_pod h3 a"):
            href = link.get("href")

            if not href:
                continue

            absolute_url = urljoin(current_url, href)
            discovered_urls.append(absolute_url)

        next_link = soup.select_one("li.next a")

        if catalogue_pages == 3:
            break

        if not next_link:
            raise RuntimeError(
                f"Next page link not found on catalogue page {catalogue_pages}"
            )

        next_href = next_link.get("href")

        current_url = urljoin(current_url, next_href)

        sleep(REQUEST_DELAY)

    unique_urls = list(dict.fromkeys(discovered_urls))

    print(f"catalogue_pages={catalogue_pages}")
    print(f"discovered={len(discovered_urls)}")
    print(f"unique_urls={len(unique_urls)}")

    return unique_urls


if __name__ == "__main__":
    discover_books()