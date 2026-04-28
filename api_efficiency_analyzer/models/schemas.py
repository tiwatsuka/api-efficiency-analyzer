from __future__ import annotations

from datetime import datetime, timezone


def iso8601_utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def profile_schema(
    api: str,
    steady_duration_sec: int,
    calls: int,
    cycles_per_call: int,
) -> dict:
    return {
        "api": api,
        "profile_version": "1.0",
        "measurement": {
            "steady_duration_sec": steady_duration_sec,
            "calls": calls,
        },
        "efficiency": {
            "cycles_per_call": cycles_per_call,
        },
        "generated_at": iso8601_utc_now(),
    }


def analysis_schema(
    target_api: str,
    duration_sec: int,
    target_total: int,
    target_success: int,
    target_failed: int,
    auth_api: str,
    auth_total: int,
    total_cycles: int,
    auth_estimated: int,
    target_estimated: int,
    target_cycles_per_call: int,
) -> dict:
    return {
        "target_api": target_api,
        "steady_state": {
            "duration_sec": duration_sec,
        },
        "api_calls": {
            target_api: {
                "total": target_total,
                "success": target_success,
                "failed": target_failed,
            },
            auth_api: {
                "total": auth_total,
            },
        },
        "cycles": {
            "total": total_cycles,
            "auth_estimated": auth_estimated,
            "target_estimated": target_estimated,
        },
        "efficiency": {
            "cycles_per_call": target_cycles_per_call,
        },
    }
