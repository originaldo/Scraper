"""Command-line entry point.

Examples::

    # Run a config file, printing JSON to stdout
    python -m scraper examples/quotes.yaml

    # Override the output destination (format inferred from extension)
    python -m scraper examples/books.yaml -o books.csv

    # Scrape a single URL ad hoc without a config file
    python -m scraper --url https://example.com \\
        --item "article" --field "title:h2" --field "link:a@href"
"""

from __future__ import annotations

import argparse
import logging
import sys

from . import __version__
from .config import Config, Field
from .output import write
from .scraper import scrape


def _parse_inline_field(spec: str) -> Field:
    """Parse a ``name:selector@attr`` shorthand for --field."""
    name, _, rest = spec.partition(":")
    name = name.strip()
    if not name:
        raise argparse.ArgumentTypeError(f"invalid --field (missing name): {spec!r}")
    selector, sep, attr = rest.partition("@")
    selector = selector.strip() or None
    attr = attr.strip() if sep else None
    return Field(name=name, selector=selector, attr=attr)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scraper",
        description="Configurable web scraper: extract records via CSS selectors.",
    )
    p.add_argument("config", nargs="?", help="Path to a YAML/JSON config file.")
    p.add_argument("-o", "--output", help="Output file (.csv or .json). Default: stdout.")
    p.add_argument(
        "-f", "--format", choices=["csv", "json"], help="Force output format."
    )
    p.add_argument("--url", action="append", help="URL to scrape (repeatable).")
    p.add_argument("--item", help="CSS selector matching each record.")
    p.add_argument(
        "--field",
        action="append",
        type=_parse_inline_field,
        metavar="NAME:SEL@ATTR",
        help="Field to extract, e.g. 'title:h2' or 'link:a@href'. Repeatable.",
    )
    p.add_argument("--render", action="store_true", help="Render JS with Playwright.")
    p.add_argument(
        "--no-robots", action="store_true", help="Do not consult robots.txt."
    )
    p.add_argument("-v", "--verbose", action="store_true", help="Verbose logging.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _config_from_args(args: argparse.Namespace) -> Config:
    if args.config:
        config = Config.load(args.config)
        # CLI flags override selected config values.
        if args.url:
            config.urls = args.url
        if args.item:
            config.item_selector = args.item
        if args.field:
            config.fields = args.field
        if args.render:
            config.render = True
        if args.no_robots:
            config.respect_robots = False
        return config

    if not args.url:
        raise SystemExit("error: provide a config file or at least one --url")

    return Config.from_dict(
        {
            "urls": args.url,
            "item_selector": args.item,
            "fields": [
                {"name": f.name, "selector": f.selector, "attr": f.attr}
                for f in (args.field or [])
            ],
            "render": args.render,
            "respect_robots": not args.no_robots,
        }
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    config = _config_from_args(args)
    records = scrape(config)
    write(records, args.output, args.format)
    logging.getLogger("scraper").info("scraped %d record(s)", len(records))
    return 0


if __name__ == "__main__":
    sys.exit(main())
