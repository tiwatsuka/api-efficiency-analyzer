from __future__ import annotations

import json
from pathlib import Path


def load_api_profile(path: str) -> dict:
    file_path = Path(path)
    data = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("API profile JSON must be an object")

    api = data.get("api")
    efficiency = data.get("efficiency")
    if not isinstance(api, str) or not api:
        raise ValueError("API profile must contain non-empty 'api'")
    if not isinstance(efficiency, dict):
        raise ValueError("API profile must contain 'efficiency' object")

    cycles_per_call = efficiency.get("cycles_per_call")
    if not isinstance(cycles_per_call, (int, float)):
        raise ValueError("API profile efficiency.cycles_per_call must be numeric")
    if cycles_per_call <= 0:
        raise ValueError("API profile efficiency.cycles_per_call must be > 0")

    return data
