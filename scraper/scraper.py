"""The orchestrator that ties fetching, parsing, and pagination together."""

from __future__ import annotations

import logging
import time

import requests

from .config import Config
from .fetcher import DEFAULT_USER_AGENT, fetch_rendered, fetch_static
from .parser import find_next_url, parse
from .robots import RobotsCache

log = logging.getLogger("scraper")


class Scraper:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.session = requests.Session()
        user_agent = config.headers.get("User-Agent", DEFAULT_USER_AGENT)
        self.robots = RobotsCache(user_agent) if config.respect_robots else None

    def run(self) -> list[dict]:
        """Scrape every start URL (following pagination) and return all records."""
        results: list[dict] = []
        for url in self.config.urls:
            results.extend(self._scrape_from(url))
        return results

    def _scrape_from(self, start_url: str) -> list[dict]:
        records: list[dict] = []
        url = start_url
        pages = 0

        while url and pages < self.config.max_pages:
            if self.robots and not self.robots.allowed(url):
                log.warning("robots.txt disallows %s; skipping", url)
                break

            if pages > 0 and self.config.delay:
                time.sleep(self.config.delay)

            log.info("fetching %s", url)
            html = self._fetch(url)
            records.extend(parse(html, self.config, base_url=url))
            pages += 1

            next_url = find_next_url(html, self.config, base_url=url)
            if next_url == url:  # guard against self-referential 'next'
                break
            url = next_url

        return records

    def _fetch(self, url: str) -> str:
        if self.config.render:
            return fetch_rendered(
                url,
                headers=self.config.headers,
                timeout=self.config.timeout,
                wait_for=self.config.wait_for,
            )
        return fetch_static(
            url,
            headers=self.config.headers,
            timeout=self.config.timeout,
            retries=self.config.retries,
            session=self.session,
        )


def scrape(config: Config) -> list[dict]:
    """Convenience wrapper: build a :class:`Scraper` and run it."""
    return Scraper(config).run()
