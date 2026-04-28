from __future__ import annotations

import math
from collections import defaultdict

from api_efficiency_analyzer.parsers.k6_metrics import K6Point


def calls_per_second_series(points: list[K6Point], api: str | None = None) -> dict[int, float]:
    series: dict[int, float] = defaultdict(float)
    for point in points:
        if point.metric != "http_reqs":
            continue
        if api is not None and point.tags.get("api") != api:
            continue
        sec = int(math.floor(point.ts_sec))
        series[sec] += point.value
    return dict(series)


def count_api_calls(
    points: list[K6Point],
    start_sec: float,
    end_sec: float,
) -> dict[str, dict[str, int]]:
    totals: dict[str, float] = defaultdict(float)
    failed: dict[str, float] = defaultdict(float)

    for point in points:
        if point.ts_sec < start_sec or point.ts_sec >= end_sec:
            continue

        api = point.tags.get("api")
        if not api:
            continue

        if point.metric == "http_reqs":
            totals[api] += point.value
        elif point.metric == "http_req_failed":
            failed[api] += point.value

    result: dict[str, dict[str, int]] = {}
    apis = set(totals) | set(failed)
    for api in sorted(apis):
        total = int(round(totals.get(api, 0.0)))
        fail = int(round(failed.get(api, 0.0)))
        success = max(0, total - fail)
        result[api] = {
            "total": total,
            "success": success,
            "failed": fail,
        }

    return result
