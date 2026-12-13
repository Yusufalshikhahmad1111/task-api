# Polite Scraper

A small Python scraping pipeline that collects the first three catalogue pages from **Books to Scrape**, visits the 60 discovered book pages, extracts structured data, normalizes and validates it, caches downloaded HTML, survives a broken page, and writes an honest run report.

## Target classification

This project targets **Books to Scrape**:

https://books.toscrape.com/

Books to Scrape is a public practice sandbox intended for learning web scraping.

### Scope

The scraper processes only:

- the first three catalogue pages
- the 60 unique book detail pages discovered from those pages

It does not crawl beyond this scope.

### Robots check

I requested:

https://books.toscrape.com/robots.txt

The server returned **HTTP 404 Not Found**, so no robots.txt file was found.

A missing robots.txt file is not treated as permission to scrape other websites.

I will not reuse this code on another site without checking its rules and terms first.

## Tech stack

- Python 3.10+
- Requests
- Beautiful Soup
- Pydantic
- JSON

## Installation

Install the required packages:

```powershell
pip install requests beautifulsoup4 pydantic
```

## Run

From the `scraper` directory:

```powershell
python src\main.py
```

The scraper caches downloaded HTML under `cache/` so repeated development runs do not repeatedly request the same pages.

## Data pipeline

```text
catalogue pages
      ↓
discover book URLs
      ↓
fetch and cache detail pages
      ↓
extract raw fields
      ↓
normalize values
      ↓
validate with Pydantic
      ↓
books.json / errors.json
      ↓
run-report.json
```

## Record schema

Each valid record contains:

```json
{
  "title": "A Light in the Attic",
  "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
  "price_text": "£51.77",
  "price_gbp": 51.77,
  "availability_text": "In stock (22 available)",
  "rating_text": "Three",
  "description": "...",
  "source_page": "https://books.toscrape.com/",
  "fetched_at": "2026-12-13T21:51:34+00:00"
}
```

`price_text` is kept as the original scraped value, while `price_gbp` is the normalized numeric value.

Records are validated with Pydantic before they are stored. Invalid records are written to `output/errors.json` with the validation reason.

## Politeness rules

This scraper follows these rules:

- identifies itself with a descriptive `User-Agent`
- uses a 10-second request timeout
- waits at least 0.5 seconds between real requests
- checks the HTTP status before parsing a page
- caches downloaded HTML during development
- retries once for timeouts and HTTP 5xx responses
- does not retry 403 or 404 responses
- does not crawl outside the first three catalogue pages and their 60 discovered books

## Why no browser?

The core assignment does not need a browser because the required book data is already present in the HTML returned by the server. Using a browser would add unnecessary cost and complexity.

## Real run report

A clean run produced:

```json
{
  "started_at": "2026-12-13T22:28:11.916205+00:00",
  "duration_seconds": 2.548,
  "pages_fetched": 0,
  "cache_hits": 63,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 1
}
```

The `failed_pages: 1` result came from a deliberately fake URL used during the failure-handling test. The run completed successfully and the 60 valid records survived.

A normal run after removing the test URL reports `failed_pages: 0`.

## Ethics

Use an official API when one exists.

Never bypass logins, paywalls, access controls, or blocks.

Collect only the data needed for the task and respect the target site's rules and terms.

## Limitation

This project is intentionally small and limited to a public practice sandbox. It is not designed as a general-purpose production crawler.

The scraper currently uses a single retry for timeouts and server errors rather than a full production backoff strategy.

## Sample output

A small sample of the validated records is included in:

```text
sample/books.sample.json
```