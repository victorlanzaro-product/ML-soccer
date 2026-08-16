"""Small dependency-free temporal baseline and ridge candidate evaluation."""

from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import date, datetime, timedelta


def mean(values: Iterable[float]) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def mae(actual: list[float], predicted: list[float]) -> float:
    return mean(abs(a - p) for a, p in zip(actual, predicted, strict=True))


def rmse(actual: list[float], predicted: list[float]) -> float:
    return math.sqrt(mean((a - p) ** 2 for a, p in zip(actual, predicted, strict=True)))


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: (values[index], index))
    ranks = [0.0] * len(values)
    cursor = 0
    while cursor < len(order):
        end = cursor + 1
        while end < len(order) and values[order[end]] == values[order[cursor]]:
            end += 1
        midrank = (cursor + 1 + end) / 2.0
        for position in range(cursor, end):
            ranks[order[position]] = midrank
        cursor = end
    return ranks


def spearman(actual: list[float], predicted: list[float]) -> float | None:
    if len(actual) < 2:
        return None
    ar, pr = _ranks(actual), _ranks(predicted)
    am, pm = mean(ar), mean(pr)
    numerator = sum((a - am) * (p - pm) for a, p in zip(ar, pr, strict=True))
    denominator = math.sqrt(sum((a - am) ** 2 for a in ar) * sum((p - pm) ** 2 for p in pr))
    return None if denominator == 0 else numerator / denominator


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    """Gaussian elimination with deterministic pivoting."""
    n = len(vector)
    augmented = [row[:] + [vector[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: (abs(augmented[row][col]), -row))
        if abs(augmented[pivot][col]) < 1e-12:
            raise ValueError("singular ridge system")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        divisor = augmented[col][col]
        augmented[col] = [value / divisor for value in augmented[col]]
        for row in range(n):
            if row == col:
                continue
            factor = augmented[row][col]
            augmented[row] = [
                value - factor * base
                for value, base in zip(augmented[row], augmented[col], strict=True)
            ]
    return [augmented[row][-1] for row in range(n)]


def fit_ridge(features: list[list[float]], target: list[float], alpha: float = 10.0) -> list[float]:
    if not features or len(features) != len(target):
        raise ValueError("features and target must have equal non-zero length")
    design = [[1.0, *row] for row in features]
    width = len(design[0])
    xtx = [[0.0] * width for _ in range(width)]
    xty = [0.0] * width
    for row, y in zip(design, target, strict=True):
        for i in range(width):
            xty[i] += row[i] * y
            for j in range(width):
                xtx[i][j] += row[i] * row[j]
    for index in range(1, width):  # do not regularize intercept
        xtx[index][index] += alpha
    return _solve(xtx, xty)


def predict_ridge(features: list[list[float]], coefficients: list[float]) -> list[float]:
    return [coefficients[0] + sum(c * x for c, x in zip(coefficients[1:], row, strict=True)) for row in features]


def _available_by_cutoff(row: dict[str, object]) -> bool:
    """Return whether a feature row was available by its season cutoff.

    The synthetic source publishes a season aggregate on the day after the
    season end.  Keeping this check in the temporal evaluator makes a future
    ``available_at`` mutation fail loudly instead of silently entering a fold.
    """
    available_at = row.get("available_at")
    season_end = row.get("season_end")
    if available_at is None or season_end is None:
        raise ValueError("temporal rows require available_at and season_end")
    available = datetime.fromisoformat(str(available_at).replace("Z", "+00:00")).date()
    cutoff = date.fromisoformat(str(season_end)) + timedelta(days=1)
    return available <= cutoff


def evaluate_temporal(rows: list[dict[str, object]]) -> dict[str, object]:
    """Fit 2023→2024, test 2024→2025; never fit a transform on test rows."""
    by_key = {(str(row["player_id"]), int(str(row["season_label"]))): row for row in rows}

    def pairs(feature_year: int, target_year: int) -> list[tuple[dict[str, object], dict[str, object]]]:
        result = []
        for (player_id, year), feature_row in sorted(by_key.items()):
            target_row = by_key.get((player_id, target_year))
            if year == feature_year and target_row is not None:
                if not _available_by_cutoff(feature_row):
                    raise ValueError(
                        f"temporal leakage: {player_id} feature season {feature_year} "
                        "was unavailable at the prediction cutoff"
                    )
                if feature_row.get("performance_score") is not None and target_row.get("performance_score") is not None:
                    result.append((feature_row, target_row))
        return result

    train_pairs = pairs(2023, 2024)
    test_pairs = pairs(2024, 2025)
    feature_names = ["performance_score", "age_potential_score", "confidence_score", "cost_relative_score"]

    def vector(row: dict[str, object]) -> list[float]:
        return [float(row[name]) / 100.0 for name in feature_names]

    train_x = [vector(current) for current, _ in train_pairs]
    train_y = [float(future["performance_score"]) for _, future in train_pairs]
    test_x = [vector(current) for current, _ in test_pairs]
    test_y = [float(future["performance_score"]) for _, future in test_pairs]
    coefficients = fit_ridge(train_x, train_y, alpha=10.0)
    candidate_predictions = [max(0.0, min(100.0, value)) for value in predict_ridge(test_x, coefficients)]
    baseline_predictions = [float(current["performance_score"]) for current, _ in test_pairs]
    candidate_metrics = {
        "mae": round(mae(test_y, candidate_predictions), 8),
        "rmse": round(rmse(test_y, candidate_predictions), 8),
        "spearman": None if spearman(test_y, candidate_predictions) is None else round(float(spearman(test_y, candidate_predictions)), 8),
        "n": len(test_y),
    }
    baseline_metrics = {
        "mae": round(mae(test_y, baseline_predictions), 8),
        "rmse": round(rmse(test_y, baseline_predictions), 8),
        "spearman": None if spearman(test_y, baseline_predictions) is None else round(float(spearman(test_y, baseline_predictions)), 8),
        "n": len(test_y),
    }
    candidate_wins = (
        candidate_metrics["mae"] < baseline_metrics["mae"]
        and candidate_metrics["spearman"] is not None
        and baseline_metrics["spearman"] is not None
        and candidate_metrics["spearman"] > baseline_metrics["spearman"]
    )
    return {
        "split": {
            "training_examples": {"feature_season": "2023", "target_season": "2024"},
            "validation_seasons": [],
            "test_examples": {"feature_season": "2024", "target_season": "2025"},
            "leakage_rule": "feature.available_at <= feature season end + 1 day and feature season < target season",
        },
        "feature_names": feature_names,
        "ridge_alpha": 10.0,
        "ridge_coefficients": [round(value, 12) for value in coefficients],
        "baseline_metrics": baseline_metrics,
        "candidate_metrics": candidate_metrics,
        "selected_model": "ridge-v1" if candidate_wins else "persistence-baseline-v1",
        "selection_reason": (
            "candidate improved both MAE and Spearman on the untouched synthetic test split"
            if candidate_wins
            else "baseline retained because candidate did not improve both predeclared metrics"
        ),
        "limitations": [
            "synthetic data cannot validate real-world predictive quality",
            "three seasons permit one train transition and one test transition; no tuning split",
            "small sample: uncertainty/significance claims are not supported",
        ],
    }
