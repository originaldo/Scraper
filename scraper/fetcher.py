"""Fetching page HTML, with optional JavaScript rendering.

Two strategies are provided:

* :func:`fetch_static` — a plain HTTP GET via ``requests`` with retries and
  exponential backoff. Fast and dependency-light; use for server-rendered HTML.
* :func:`fetch_rendered` — drives a headless Chromium via Playwright so that
  JavaScript runs before the HTML is captured. Only imported on demand, so the
  scraper works without Playwright installed as long as ``render`` is false.
"""

from __future__ import annotations

import logging
import time

import requests

log = logging.getLogger("scraper.fetcher")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; ConfigurableScraper/0.1; "
    "+https://github.com/originaldo/scraper)"
)


def fetch_static(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
    retries: int = 3,
    session: requests.Session | None = None,
) -> str:
    """Return the HTML for ``url`` using a plain HTTP GET.

    Retries transient failures with exponential backoff (1s, 2s, 4s, ...).
    Raises the last exception if every attempt fails.
    """

    merged = {"User-Agent": DEFAULT_USER_AGENT}
    merged.update(headers or {})
    sess = session or requests.Session()

    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = sess.get(url, headers=merged, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as exc:
            last_exc = exc
            wait = 2 ** (attempt - 1)
            log.warning(
                "fetch failed (%s/%s) for %s: %s; retrying in %ss",
                attempt,
                retries,
                url,
                exc,
                wait,
            )
            if attempt < retries:
                time.sleep(wait)

    assert last_exc is not None
    raise last_exc


def fetch_rendered(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
    wait_for: str | None = None,
) -> str:
    """Return the HTML for ``url`` after JavaScript has executed.

    Requires Playwright and a Chromium install::

        pip install playwright
        playwright install chromium
    """

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "render: true requires Playwright. Install it with "
            "'pip install playwright' then 'playwright install chromium'."
        ) from exc

    timeout_ms = int(timeout * 1000)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            context = browser.new_context(
                user_agent=(headers or {}).get("User-Agent", DEFAULT_USER_AGENT),
                extra_http_headers={
                    k: v for k, v in (headers or {}).items() if k != "User-Agent"
                },
            )
            page = context.new_page()
            page.goto(url, timeout=timeout_ms, wait_until="networkidle")
            if wait_for:
                page.wait_for_selector(wait_for, timeout=timeout_ms)
            return page.content()
        finally:
            browser.close()
