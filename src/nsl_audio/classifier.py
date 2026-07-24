from __future__ import annotations

import numpy as np

from .segments import LABELS


class MultilabelSVM:
    """Três SVMs binárias calibradas, uma por rótulo independente.

    Como não há arbitragem por ``argmax``, música, voz e outro podem estar
    simultaneamente ativos no mesmo frame.
    """

    def __init__(self, c: float = 10.0, gamma: str | float = "scale") -> None:
        from sklearn.multiclass import OneVsRestClassifier
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        from sklearn.calibration import CalibratedClassifierCV
        from sklearn.svm import SVC

        self.model = make_pipeline(
            StandardScaler(),
            OneVsRestClassifier(
                CalibratedClassifierCV(
                    SVC(C=c, gamma=gamma, kernel="rbf", class_weight="balanced"),
                    cv=3,
                    ensemble=False,
                )
            ),
        )
        self.feature_count_: int | None = None

    def fit(self, features: np.ndarray, targets: np.ndarray) -> "MultilabelSVM":
        x = _features(features)
        y = np.asarray(targets)
        if y.shape != (x.shape[0], len(LABELS)):
            raise ValueError("targets deve ter forma [amostras, 3]")
        if not np.all((y == 0) | (y == 1)):
            raise ValueError("targets deve conter somente 0 e 1")
        if np.any(y.sum(axis=0) == 0) or np.any(y.sum(axis=0) == y.shape[0]):
            raise ValueError("Cada rótulo precisa de exemplos positivos e negativos")
        self.model.fit(x, y)
        self.feature_count_ = x.shape[1]
        return self

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        x = _features(features)
        if self.feature_count_ is None:
            raise RuntimeError("O classificador ainda não foi ajustado")
        if x.shape[1] != self.feature_count_:
            raise ValueError(f"Esperadas {self.feature_count_} características")
        probabilities = np.asarray(self.model.predict_proba(x), dtype=np.float64)
        return np.clip(probabilities, 0.0, 1.0)

    def predict(self, features: np.ndarray, thresholds: np.ndarray | None = None) -> np.ndarray:
        limits = np.full(len(LABELS), 0.5) if thresholds is None else np.asarray(thresholds)
        if limits.shape != (len(LABELS),):
            raise ValueError("thresholds deve ter três valores")
        return (self.predict_proba(features) >= limits).astype(np.uint8)


def _features(value: np.ndarray) -> np.ndarray:
    result = np.asarray(value, dtype=np.float64)
    if result.ndim != 2 or min(result.shape) == 0 or not np.all(np.isfinite(result)):
        raise ValueError("features deve ser uma matriz 2D finita")
    return result
