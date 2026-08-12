"""Offline tests for parsing and output — no network required."""

from __future__ import annotations

import json

import pytest

from scraper.config import Config
from scraper.output import write
from scraper.parser import find_next_url, parse

SAMPLE_HTML = """
<html><body>
  <div class="quote">
    <span class="text">The first quote</span>
    <small class="author">Ada</small>
    <div class="tags"><a class="tag" href="/t/a">a</a><a class="tag" href="/t/b">b</a></div>
  </div>
  <div class="quote">
    <span class="text">The second quote</span>
    <small class="author">Alan</small>
    <div class="tags"><a class="tag" href="/t/c">c</a></div>
  </div>
  <nav><a class="next" href="/page/2/">Next</a></nav>
</body></html>
"""


def make_config(**overrides):
    data = {
        "url": "https://example.com/",
        "item_selector": "div.quote",
        "fields": [
            {"name": "text", "selector": "span.text"},
            {"name": "author", "selector": "small.author"},
            {"name": "tags", "selector": "div.tags a.tag", "many": True},
            {"name": "first_tag_url", "selector": "div.tags a.tag", "attr": "href"},
        ],
    }
    data.update(overrides)
    return Config.from_dict(data)


def test_parse_extracts_records():
    records = parse(SAMPLE_HTML, make_config(), base_url="https://example.com/")
    assert len(records) == 2
    assert records[0]["text"] == "The first quote"
    assert records[0]["author"] == "Ada"
    assert records[0]["tags"] == ["a", "b"]


def test_relative_urls_are_resolved():
    records = parse(SAMPLE_HTML, make_config(), base_url="https://example.com/")
    assert records[0]["first_tag_url"] == "https://example.com/t/a"


def test_missing_selector_yields_none():
    cfg = make_config(fields=[{"name": "nope", "selector": ".does-not-exist"}])
    records = parse(SAMPLE_HTML, cfg, base_url="https://example.com/")
    assert records[0]["nope"] is None


def test_find_next_url_resolves_pagination():
    cfg = make_config(pagination={"next": "a.next"})
    nxt = find_next_url(SAMPLE_HTML, cfg, base_url="https://example.com/page/1/")
    assert nxt == "https://example.com/page/2/"


def test_no_item_selector_treats_page_as_single_record():
    cfg = Config.from_dict(
        {"url": "https://example.com/", "fields": [{"name": "author", "selector": "small.author"}]}
    )
    records = parse(SAMPLE_HTML, cfg, base_url="https://example.com/")
    assert len(records) == 1
    assert records[0]["author"] == "Ada"


def test_write_json_and_csv(tmp_path):
    records = parse(SAMPLE_HTML, make_config(), base_url="https://example.com/")

    json_path = tmp_path / "out.json"
    write(records, str(json_path))
    loaded = json.loads(json_path.read_text())
    assert loaded[1]["author"] == "Alan"

    csv_path = tmp_path / "out.csv"
    write(records, str(csv_path))
    text = csv_path.read_text()
    assert "text,author,tags,first_tag_url" in text
    assert "a | b" in text  # list flattened for CSV


def test_from_dict_requires_url():
    with pytest.raises(ValueError):
        Config.from_dict({"fields": []})
