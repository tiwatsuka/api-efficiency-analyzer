from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CycleSample:
    time: float
    cpu_cycles: float


def load_cycles_csv(path: str) -> list[CycleSample]:
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("cycles CSV has no header")

        expected = {"time", "cpu_cycles"}
        missing = sorted(expected - set(reader.fieldnames))
        if missing:
            raise ValueError(f"Missing required cycles CSV columns: {', '.join(missing)}")

        samples: list[CycleSample] = []
        for row in reader:
            try:
                t = float(row["time"])
                cycles = float(row["cpu_cycles"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid cycles CSV row: {row}") from exc
            if cycles < 0:
                raise ValueError("cycles CSV cpu_cycles must be non-negative")
            samples.append(CycleSample(time=t, cpu_cycles=cycles))

    if len(samples) < 2:
        raise ValueError("cycles CSV requires at least 2 rows")

    samples.sort(key=lambda s: s.time)
    for i in range(1, len(samples)):
        if samples[i].time <= samples[i - 1].time:
            raise ValueError("cycles CSV time values must be strictly increasing")

    return samples
