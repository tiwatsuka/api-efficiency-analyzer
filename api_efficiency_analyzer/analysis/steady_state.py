from __future__ import annotations


def detect_steady_window(
    per_second_rate: dict[int, float],
    min_rate: float,
) -> tuple[int, int]:
    if not per_second_rate:
        raise ValueError("No rate samples were found for steady-state detection")

    valid_seconds = sorted(sec for sec, rate in per_second_rate.items() if rate >= min_rate)
    if not valid_seconds:
        raise ValueError(
            "No steady-state segment found; observed rate never reached threshold"
        )

    best_start = valid_seconds[0]
    best_end = valid_seconds[0]
    cur_start = valid_seconds[0]
    cur_end = valid_seconds[0]

    for sec in valid_seconds[1:]:
        if sec == cur_end + 1:
            cur_end = sec
            continue

        if (cur_end - cur_start) > (best_end - best_start):
            best_start, best_end = cur_start, cur_end
        cur_start = sec
        cur_end = sec

    if (cur_end - cur_start) > (best_end - best_start):
        best_start, best_end = cur_start, cur_end

    return best_start, best_end + 1
