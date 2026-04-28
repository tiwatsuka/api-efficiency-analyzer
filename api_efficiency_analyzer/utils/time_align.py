from __future__ import annotations

from api_efficiency_analyzer.parsers.cycles_csv import CycleSample


def align_window_to_cycles(
    start_sec: float,
    end_sec: float,
    cycles: list[CycleSample],
) -> tuple[float, float]:
    min_time = cycles[0].time
    max_time = cycles[-1].time

    aligned_start = max(start_sec, min_time)
    aligned_end = min(end_sec, max_time)
    if aligned_end <= aligned_start:
        raise ValueError("No overlap between steady-state window and cycles data")
    return aligned_start, aligned_end


def total_cycles_in_window(
    cycles: list[CycleSample],
    start_sec: float,
    end_sec: float,
) -> int:
    if end_sec <= start_sec:
        raise ValueError("Invalid window; end time must be greater than start time")

    # cpu_cycles is a delta value for interval (prev_time, current_time].
    # We integrate proportional overlap between the requested window and
    # each sample interval.
    consumed = 0.0
    for i in range(1, len(cycles)):
        left = cycles[i - 1].time
        right = cycles[i].time
        interval_duration = right - left
        if interval_duration <= 0:
            raise ValueError("cycles CSV contains non-positive interval duration")

        overlap_start = max(start_sec, left)
        overlap_end = min(end_sec, right)
        if overlap_end <= overlap_start:
            continue

        overlap_ratio = (overlap_end - overlap_start) / interval_duration
        consumed += cycles[i].cpu_cycles * overlap_ratio

    if consumed < 0:
        raise ValueError("Computed negative cycle consumption in window")
    return int(round(consumed))
