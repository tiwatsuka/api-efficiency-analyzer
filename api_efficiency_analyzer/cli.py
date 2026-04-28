from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from api_efficiency_analyzer.analysis.api_call_counter import (
    calls_per_second_series,
    count_api_calls,
)
from api_efficiency_analyzer.analysis.efficiency import (
    cycles_per_call,
    estimate_target_cycles,
)
from api_efficiency_analyzer.analysis.steady_state import detect_steady_window
from api_efficiency_analyzer.models.schemas import analysis_schema, profile_schema
from api_efficiency_analyzer.parsers.api_profile import load_api_profile
from api_efficiency_analyzer.parsers.cycles_csv import load_cycles_csv
from api_efficiency_analyzer.parsers.k6_metrics import load_k6_points, validate_required_metrics
from api_efficiency_analyzer.utils.time_align import align_window_to_cycles, total_cycles_in_window


def _write_json(path: str, payload: dict) -> None:
    out_path = Path(path)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def _resolve_steady_window(
    points,
    api_name: str,
    steady_rate: float,
    steady_threshold: float,
) -> tuple[int, int]:
    per_second_rate = calls_per_second_series(points, api=api_name)
    min_rate = steady_rate * steady_threshold
    return detect_steady_window(per_second_rate, min_rate=min_rate)


def run_profile(args: argparse.Namespace) -> int:
    points = load_k6_points(args.k6_metrics)
    validate_required_metrics(points)

    start, end = _resolve_steady_window(
        points=points,
        api_name=args.api,
        steady_rate=args.steady_rate,
        steady_threshold=args.steady_threshold,
    )

    cycles = load_cycles_csv(args.cycles)
    aligned_start, aligned_end = align_window_to_cycles(start, end, cycles)
    steady_cycles = total_cycles_in_window(cycles, aligned_start, aligned_end)

    by_api = count_api_calls(points, aligned_start, aligned_end)
    api_counts = by_api.get(args.api, {"total": 0, "success": 0, "failed": 0})
    api_total = api_counts["total"]
    if api_total <= 0:
        raise ValueError(f"No API calls were found for '{args.api}' in steady state")

    eff = cycles_per_call(steady_cycles, api_total)
    payload = profile_schema(
        api=args.api,
        steady_duration_sec=int(round(aligned_end - aligned_start)),
        calls=api_total,
        cycles_per_call=eff,
    )
    _write_json(args.output, payload)
    return 0


def run_analyze(args: argparse.Namespace) -> int:
    auth_profile = load_api_profile(args.auth_profile)
    auth_api = str(auth_profile["api"])
    auth_cpc = float(auth_profile["efficiency"]["cycles_per_call"])

    points = load_k6_points(args.k6_metrics)
    validate_required_metrics(points)

    start, end = _resolve_steady_window(
        points=points,
        api_name=args.target_api,
        steady_rate=args.steady_rate,
        steady_threshold=args.steady_threshold,
    )

    cycles = load_cycles_csv(args.cycles)
    aligned_start, aligned_end = align_window_to_cycles(start, end, cycles)
    steady_cycles = total_cycles_in_window(cycles, aligned_start, aligned_end)

    by_api = count_api_calls(points, aligned_start, aligned_end)

    target_counts = by_api.get(args.target_api, {"total": 0, "success": 0, "failed": 0})
    auth_counts = by_api.get(auth_api, {"total": 0, "success": 0, "failed": 0})

    target_total = target_counts["total"]
    if target_total <= 0:
        raise ValueError(f"No target API calls were found for '{args.target_api}'")

    auth_total = auth_counts["total"]
    auth_estimated = int(round(auth_total * auth_cpc))
    target_estimated = estimate_target_cycles(
        total_cycles=steady_cycles,
        auth_calls=auth_total,
        auth_cycles_per_call=auth_cpc,
    )
    target_cpc = cycles_per_call(target_estimated, target_total)

    payload = analysis_schema(
        target_api=args.target_api,
        duration_sec=int(round(aligned_end - aligned_start)),
        target_total=target_counts["total"],
        target_success=target_counts["success"],
        target_failed=target_counts["failed"],
        auth_api=auth_api,
        auth_total=auth_total,
        total_cycles=steady_cycles,
        auth_estimated=auth_estimated,
        target_estimated=target_estimated,
        target_cycles_per_call=target_cpc,
    )
    _write_json(args.output, payload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="api-efficiency-analyzer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    profile = subparsers.add_parser("profile", help="Generate an API efficiency profile")
    profile.add_argument("--k6-metrics", required=True)
    profile.add_argument("--cycles", required=True)
    profile.add_argument("--api", required=True)
    profile.add_argument("--steady-rate", required=True, type=float)
    profile.add_argument("--steady-threshold", required=True, type=float)
    profile.add_argument("--output", required=True)
    profile.set_defaults(func=run_profile)

    analyze = subparsers.add_parser("analyze", help="Analyze a composite scenario")
    analyze.add_argument("--k6-metrics", required=True)
    analyze.add_argument("--cycles", required=True)
    analyze.add_argument("--auth-profile", required=True)
    analyze.add_argument("--target-api", required=True)
    analyze.add_argument("--steady-rate", required=True, type=float)
    analyze.add_argument("--steady-threshold", required=True, type=float)
    analyze.add_argument("--output", required=True)
    analyze.set_defaults(func=run_analyze)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
