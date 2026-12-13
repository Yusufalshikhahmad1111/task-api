# Polite Scraper

## Target classification

This scraper targets **Books to Scrape**:

https://books.toscrape.com/

Books to Scrape is a public practice sandbox intended for learning web scraping.

### Scope

The scraper will collect data only from the first three catalogue pages and the 60 book detail pages discovered from them.

The collected fields are:

- title
- product_url
- price_text
- availability_text
- rating_text
- description
- source_page
- fetched_at

### Robots check

I requested:

https://books.toscrape.com/robots.txt

The server returned **HTTP 404 Not Found**, so no robots.txt file was found.

A missing robots.txt file is not treated as permission to scrape other websites.

### Ethics

I will not reuse this code on another site without checking its rules and terms first.