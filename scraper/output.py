"""Writing extracted records to CSV or JSON."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Iterable, Sequence


def write(records: Sequence[dict], path: str | None, fmt: str | None = None) -> None:
    """Write ``records`` to ``path`` (or stdout when ``path`` is None).

    The format is inferred from the file extension when ``fmt`` is not given,
    defaulting to JSON for stdout.
    """

    fmt = (fmt or _infer_format(path)).lower()
    if fmt == "csv":
        _write_csv(records, path)
    elif fmt == "json":
        _write_json(records, path)
    else:
        raise ValueError(f"unsupported output format: {fmt!r}")


def _infer_format(path: str | None) -> str:
    if not path:
        return "json"
    suffix = Path(path).suffix.lower()
    return "csv" if suffix == ".csv" else "json"


def _write_json(records: Sequence[dict], path: str | None) -> None:
    text = json.dumps(list(records), ensure_ascii=False, indent=2)
    if path:
        Path(path).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")


def _write_csv(records: Sequence[dict], path: str | None) -> None:
    fieldnames = _collect_fieldnames(records)
    handle = open(path, "w", newline="", encoding="utf-8") if path else sys.stdout
    try:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow({k: _flatten(v) for k, v in record.items()})
    finally:
        if path:
            handle.close()


def _collect_fieldnames(records: Iterable[dict]) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for record in records:
        for key in record:
            if key not in seen:
                seen.add(key)
                names.append(key)
    return names


def _flatten(value):
    """Render list values as a pipe-joined string for CSV cells."""
    if isinstance(value, list):
        return " | ".join("" if v is None else str(v) for v in value)
    return "" if value is None else value
