"""A tiny robots.txt gate.

Fetches and caches robots.txt per host and answers whether a URL may be
crawled by our user-agent. Fails open: if robots.txt can't be fetched, we
assume crawling is allowed (matching common crawler behavior).
"""

from __future__ import annotations

import logging
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from .fetcher import DEFAULT_USER_AGENT

log = logging.getLogger("scraper.robots")


class RobotsCache:
    def __init__(self, user_agent: str = DEFAULT_USER_AGENT) -> None:
        self.user_agent = user_agent
        self._parsers: dict[str, RobotFileParser | None] = {}

    def allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        host = f"{parsed.scheme}://{parsed.netloc}"
        parser = self._parsers.get(host, "unset")

        if parser == "unset":
            parser = self._load(host)
            self._parsers[host] = parser

        if parser is None:  # couldn't load robots.txt -> allow
            return True
        return parser.can_fetch(self.user_agent, url)

    def _load(self, host: str) -> RobotFileParser | None:
        rp = RobotFileParser()
        rp.set_url(f"{host}/robots.txt")
        try:
            rp.read()
            return rp
        except Exception as exc:  # network error, 4xx/5xx, etc.
            log.debug("could not read robots.txt for %s: %s", host, exc)
            return None
