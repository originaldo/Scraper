"""Loading and validation of scrape configurations.

A config describes *what* to scrape and *how* to extract it. It can be written
as YAML or JSON. See ``examples/`` for complete, runnable configs.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - yaml is a declared dependency
    yaml = None


@dataclass
class Field:
    """One column to extract from each record.

    Attributes:
        name: Output key for the extracted value.
        selector: CSS selector, evaluated relative to the record element.
            If omitted, the record element itself is used.
        attr: Element attribute to read (e.g. ``href``, ``src``). When ``None``
            the element's text content is used.
        many: Collect every match into a list instead of the first match.
    """

    name: str
    selector: str | None = None
    attr: str | None = None
    many: bool = False


@dataclass
class Config:
    """A complete scrape specification.

    Attributes:
        urls: One or more pages to scrape.
        item_selector: CSS selector matching each record on a page. When
            omitted, the whole page is treated as a single record.
        fields: The values to pull out of each record.
        render: Use a headless browser (Playwright) instead of requests.
            Required for pages whose content is populated by JavaScript.
        wait_for: When rendering, a CSS selector to wait for before scraping.
        pagination: Optional ``next`` selector (CSS) whose ``href`` is followed
            to crawl subsequent pages, up to ``max_pages``.
        max_pages: Safety limit on pages followed via pagination per start URL.
        headers: Extra HTTP headers merged into each request.
        delay: Seconds to sleep between requests, for politeness/rate-limiting.
        timeout: Per-request timeout in seconds.
        retries: How many times to retry a failed fetch.
        respect_robots: Honor the site's robots.txt before fetching.
    """

    urls: list[str]
    item_selector: str | None = None
    fields: list[Field] = field(default_factory=list)
    render: bool = False
    wait_for: str | None = None
    pagination: str | None = None
    max_pages: int = 1
    headers: dict[str, str] = field(default_factory=dict)
    delay: float = 1.0
    timeout: float = 30.0
    retries: int = 3
    respect_robots: bool = True

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Config":
        raw_urls = data.get("urls") or ([data["url"]] if data.get("url") else [])
        if not raw_urls:
            raise ValueError("config must define 'url' or 'urls'")
        if isinstance(raw_urls, str):
            raw_urls = [raw_urls]

        fields = [_parse_field(f) for f in data.get("fields", [])]

        pagination = data.get("pagination")
        if isinstance(pagination, dict):
            max_pages = int(pagination.get("max_pages", data.get("max_pages", 1)))
            pagination = pagination.get("next")
        else:
            max_pages = int(data.get("max_pages", 1))

        return cls(
            urls=list(raw_urls),
            item_selector=data.get("item_selector"),
            fields=fields,
            render=bool(data.get("render", False)),
            wait_for=data.get("wait_for"),
            pagination=pagination,
            max_pages=max_pages,
            headers=dict(data.get("headers", {})),
            delay=float(data.get("delay", 1.0)),
            timeout=float(data.get("timeout", 30.0)),
            retries=int(data.get("retries", 3)),
            respect_robots=bool(data.get("respect_robots", True)),
        )

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        path = Path(path)
        text = path.read_text(encoding="utf-8")
        if path.suffix in {".yml", ".yaml"}:
            if yaml is None:
                raise RuntimeError("PyYAML is required to read YAML configs")
            data = yaml.safe_load(text)
        else:
            data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("config root must be a mapping/object")
        return cls.from_dict(data)


def _parse_field(spec: Any) -> Field:
    if isinstance(spec, str):
        return Field(name=spec, selector=None)
    if isinstance(spec, dict):
        if "name" not in spec:
            raise ValueError(f"field is missing 'name': {spec!r}")
        return Field(
            name=spec["name"],
            selector=spec.get("selector"),
            attr=spec.get("attr"),
            many=bool(spec.get("many", False)),
        )
    raise ValueError(f"invalid field spec: {spec!r}")
