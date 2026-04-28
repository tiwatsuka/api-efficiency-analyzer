from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class K6Point:
    ts_sec: float
    metric: str
    value: float
    tags: dict[str, str]


def _parse_time(raw: str) -> datetime:
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    return datetime.fromisoformat(raw)


def _load_raw_entries(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"k6 metrics file is empty: {path}")

    if text.startswith("["):
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("k6 metrics JSON array is invalid")
        return [entry for entry in data if isinstance(entry, dict)]

    entries: list[dict[str, Any]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parsed = json.loads(line)
        if isinstance(parsed, dict):
            entries.append(parsed)
    return entries


def load_k6_points(path: str) -> list[K6Point]:
    entries = _load_raw_entries(Path(path))

    raw_points: list[tuple[datetime, str, float, dict[str, str]]] = []
    for entry in entries:
        if entry.get("type") != "Point":
            continue
        metric = str(entry.get("metric", "")).strip()
        data = entry.get("data")
        if not metric or not isinstance(data, dict):
            continue

        raw_time = data.get("time")
        raw_value = data.get("value")
        if not isinstance(raw_time, str):
            continue

        try:
            ts = _parse_time(raw_time)
            value = float(raw_value)
        except (TypeError, ValueError):
            continue

        raw_tags = data.get("tags", {})
        tags: dict[str, str] = {}
        if isinstance(raw_tags, dict):
            for k, v in raw_tags.items():
                if isinstance(k, str) and isinstance(v, str):
                    tags[k] = v

        raw_points.append((ts, metric, value, tags))

    if not raw_points:
        raise ValueError("No k6 Point entries were found")

    t0 = min(point[0] for point in raw_points)
    points = [
        K6Point(
            ts_sec=(ts - t0).total_seconds(),
            metric=metric,
            value=value,
            tags=tags,
        )
        for ts, metric, value, tags in raw_points
    ]
    points.sort(key=lambda p: p.ts_sec)
    return points


def validate_required_metrics(points: list[K6Point]) -> None:
    required = {"http_reqs", "http_req_failed", "iterations", "vus"}
    available = {p.metric for p in points}
    missing = sorted(required - available)
    if missing:
        raise ValueError(f"Missing required k6 metrics: {', '.join(missing)}")
