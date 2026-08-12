"""Turning HTML into structured records using CSS selectors."""

from __future__ import annotations

from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .config import Config, Field

# Attributes whose values are URLs and should be resolved against the page URL.
_URL_ATTRS = {"href", "src", "data-src", "poster", "action"}


def parse(html: str, config: Config, base_url: str) -> list[dict]:
    """Extract a list of records from ``html`` according to ``config``."""

    soup = BeautifulSoup(html, "lxml")

    if config.item_selector:
        containers = soup.select(config.item_selector)
    else:
        # No item selector: the whole document is a single record.
        containers = [soup]

    records = []
    for container in containers:
        record = {f.name: _extract(container, f, base_url) for f in config.fields}
        records.append(record)
    return records


def find_next_url(html: str, config: Config, base_url: str) -> str | None:
    """Return the absolute URL of the pagination 'next' link, if any."""

    if not config.pagination:
        return None
    soup = BeautifulSoup(html, "lxml")
    el = soup.select_one(config.pagination)
    if el is None:
        return None
    href = el.get("href")
    if not href:
        return None
    return urljoin(base_url, href)


def _extract(container, field: Field, base_url: str):
    if field.selector:
        elements = container.select(field.selector)
    else:
        elements = [container]

    if field.many:
        return [_value(el, field.attr, base_url) for el in elements]

    if not elements:
        return None
    return _value(elements[0], field.attr, base_url)


def _value(element, attr: str | None, base_url: str):
    if attr:
        val = element.get(attr)
        if val is None:
            return None
        if attr in _URL_ATTRS:
            return urljoin(base_url, val)
        return val
    return element.get_text(strip=True)
