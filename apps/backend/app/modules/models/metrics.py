from __future__ import annotations

import csv
import math
import os
from pathlib import Path
from typing import Any


METRIC_FIELDS = ("mae_mean", "mae_std", "rmse_mean", "rmse_std", "r2_mean", "r2_std")


def configured_comparison_report(artifact_dir: Path) -> Path:
    configured = os.getenv("MODEL_COMPARISON_REPORT")
    if configured:
        path = Path(configured).expanduser()
        return path if path.is_absolute() else Path.cwd() / path
    return artifact_dir.parent / "final_reports" / "seed_summary.csv"


def load_comparison(report_path: Path) -> tuple[list[dict[str, Any]], str | None]:
    if not report_path.is_file():
        return [], f"Comparison report is not available: {report_path}"
    try:
        with report_path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        if len(rows) < 4 or rows[0][0] != "" or rows[0][1:7] != ["mae", "mae", "rmse", "rmse", "r2", "r2"]:
            return [], "Comparison report has an unsupported schema"
        if rows[1][1:7] != ["mean", "std", "mean", "std", "mean", "std"]:
            return [], "Comparison report is missing mean/std metric columns"
        items = []
        for row in rows[3:]:
            if len(row) < 7 or not row[0].strip():
                continue
            try:
                values = {field: float(value) for field, value in zip(METRIC_FIELDS, row[1:7])}
            except ValueError:
                return [], f"Comparison report contains non-numeric metrics for model '{row[0]}'"
            if not all(math.isfinite(value) for value in values.values()):
                return [], f"Comparison report contains non-finite metrics for model '{row[0]}'"
            items.append({"model": row[0], "metrics": values, "source": report_path.name, "evaluation": "multi_seed_validation"})
        if not items:
            return [], "Comparison report contains no model rows"
        return items, None
    except OSError as exc:
        return [], f"Comparison report could not be read: {exc}"
