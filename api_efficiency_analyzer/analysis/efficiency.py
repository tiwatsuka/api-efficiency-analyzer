from __future__ import annotations


def cycles_per_call(total_cycles: float, api_calls: int) -> int:
    if api_calls <= 0:
        raise ValueError("API call count must be greater than zero")
    if total_cycles < 0:
        raise ValueError("Total cycles must be non-negative")
    return int(round(total_cycles / api_calls))


def estimate_target_cycles(
    total_cycles: float,
    auth_calls: int,
    auth_cycles_per_call: float,
) -> int:
    if auth_calls < 0:
        raise ValueError("auth_calls must be non-negative")
    if auth_cycles_per_call <= 0:
        raise ValueError("auth_cycles_per_call must be > 0")

    target = total_cycles - (auth_calls * auth_cycles_per_call)
    if target <= 0:
        raise ValueError("Estimated target cycles are <= 0; input data is inconsistent")
    return int(round(target))
