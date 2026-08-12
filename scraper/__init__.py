"""A small, configurable web scraper.

Point it at a URL (or a list of URLs) with CSS selectors and it extracts
structured records to CSV or JSON. Static pages are fetched with requests;
JavaScript-rendered pages are handled by Playwright when ``render: true``.
"""

__version__ = "0.1.0"
