# Configurable Web Scraper

A small, dependency-light web scraper. Point it at a URL with CSS selectors and
it extracts structured records to **CSV** or **JSON**. Static pages are fetched
with `requests`; JavaScript-rendered pages are handled by Playwright when you
set `render: true`.

## Features

- **Config-driven** — describe a scrape in YAML or JSON, no code required.
- **CSS selectors** — extract text, attributes (`href`, `src`, …), or lists.
- **Pagination** — follow a "next" link across pages, with a page cap.
- **JS rendering** — opt into a headless browser for dynamic sites.
- **Polite by default** — respects `robots.txt`, sets a real User-Agent, and
  supports a per-request delay.
- **Resilient** — retries transient failures with exponential backoff.
- **Two ways to run** — a config file, or ad-hoc flags on the command line.

## Install

```bash
pip install -r requirements.txt

# Only needed if you scrape JS-rendered pages (render: true):
playwright install chromium
```

## Quick start

```bash
# Run one of the bundled examples, printing JSON to stdout
python -m scraper examples/quotes.yaml

# Write CSV instead (format inferred from the extension)
python -m scraper examples/books.yaml -o books.csv

# Scrape a single URL without a config file
python -m scraper --url https://example.com \
    --item "article" --field "title:h2" --field "link:a@href"
```

## Configuration

A config is a mapping. Minimal example:

```yaml
url: https://quotes.toscrape.com/      # or `urls:` for a list
item_selector: "div.quote"             # each record on the page
fields:
  - name: text
    selector: "span.text"              # relative to the record element
  - name: author
    selector: "small.author"
  - name: tags
    selector: "div.tags a.tag"
    many: true                         # collect all matches into a list
  - name: url
    selector: "h3 a"
    attr: href                         # read an attribute instead of text
pagination:
  next: "li.next a"                    # CSS for the "next page" link
  max_pages: 3
render: false                          # true -> use Playwright
delay: 1.0                             # seconds between requests
respect_robots: true
```

### Field reference

| Key        | Meaning                                                                 |
|------------|-------------------------------------------------------------------------|
| `name`     | Output key / column name. **Required.**                                 |
| `selector` | CSS selector relative to the record. Omit to use the record itself.     |
| `attr`     | Attribute to read (e.g. `href`, `src`). Omit to read the text content.  |
| `many`     | `true` collects every match into a list (joined with ` \| ` in CSV).    |

URL-valued attributes (`href`, `src`, …) are resolved to absolute URLs
automatically. If `item_selector` is omitted, the whole page is treated as a
single record.

### Top-level options

| Key              | Default | Meaning                                                  |
|------------------|---------|----------------------------------------------------------|
| `url` / `urls`   | —       | Start URL(s). One is required.                           |
| `item_selector`  | none    | CSS selector for each record.                            |
| `fields`         | `[]`    | List of fields to extract.                               |
| `render`         | `false` | Render JavaScript with Playwright.                       |
| `wait_for`       | none    | When rendering, CSS selector to wait for.                |
| `pagination`     | none    | `{ next: <css>, max_pages: <n> }` (or a bare selector).  |
| `delay`          | `1.0`   | Seconds to sleep between requests.                       |
| `timeout`        | `30`    | Per-request timeout (seconds).                           |
| `retries`        | `3`     | Retry attempts for failed static fetches.                |
| `respect_robots` | `true`  | Honor `robots.txt`.                                      |
| `headers`        | `{}`    | Extra HTTP headers.                                      |

## Command-line options

```
python -m scraper [config] [options]

  config                Path to a YAML/JSON config file.
  -o, --output PATH     Output file (.csv or .json). Default: stdout.
  -f, --format {csv,json}   Force output format.
  --url URL             URL to scrape (repeatable). Overrides config.
  --item SELECTOR       CSS selector for each record.
  --field NAME:SEL@ATTR Field to extract, e.g. 'title:h2' or 'link:a@href'.
  --render              Render JS with Playwright.
  --no-robots           Do not consult robots.txt.
  -v, --verbose         Verbose logging.
```

Flags override the corresponding values from a config file when both are given.

## Project layout

```
scraper/
  config.py    # Config + Field dataclasses, YAML/JSON loading
  fetcher.py   # static (requests) and rendered (Playwright) fetching
  parser.py    # HTML -> records via CSS selectors; pagination
  robots.py    # robots.txt gate
  output.py    # CSV / JSON writers
  scraper.py   # orchestration (fetch -> parse -> paginate)
  cli.py       # argparse entry point
examples/      # runnable YAML configs
tests/         # offline tests (no network needed)
```

## Testing

```bash
pip install pytest
pytest
```

The tests run fully offline against fixture HTML.

## Responsible use

Scrape only content you're allowed to. This tool respects `robots.txt` by
default and rate-limits requests — please keep it that way, obey each site's
Terms of Service, and don't overload servers.
