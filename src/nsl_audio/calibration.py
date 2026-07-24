from __future__ import annotations

import numpy as np
from sklearn.metrics import f1_score

from .segments import LABELS


def optimize_thresholds(
    targets: np.ndarray,
    probabilities: np.ndarray,
    grid: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[str, float]]:
    """Maximiza F1 de cada saída usando somente dados de validação.

    Em empates escolhe o threshold mais próximo de 0,5, evitando extremos
    arbitrários em conjuntos pequenos.
    """
    y = np.asarray(targets, dtype=np.uint8)
    p = np.asarray(probabilities, dtype=np.float64)
    if y.shape != p.shape or y.ndim != 2 or y.shape[1] != len(LABELS):
        raise ValueError("targets/probabilities devem ter forma [amostras, 3]")
    candidates = np.asarray(grid if grid is not None else np.linspace(0.05, 0.95, 91))
    if candidates.ndim != 1 or candidates.size == 0 or np.any((candidates <= 0) | (candidates >= 1)):
        raise ValueError("Grid de thresholds inválido")
    thresholds = np.empty(len(LABELS), dtype=np.float64)
    scores: dict[str, float] = {}
    for column, label in enumerate(LABELS):
        values = np.asarray(
            [f1_score(y[:, column], p[:, column] >= threshold, zero_division=0) for threshold in candidates]
        )
        best_score = float(values.max())
        tied = candidates[np.isclose(values, best_score)]
        threshold = float(tied[np.argmin(np.abs(tied - 0.5))])
        thresholds[column] = threshold
        scores[label] = best_score
    return thresholds, scores

