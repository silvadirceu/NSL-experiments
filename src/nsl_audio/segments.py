from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np

LABELS = ("musica", "voz", "outro")


@dataclass(frozen=True, order=True)
class Segment:
    label: str
    start_seconds: float
    end_seconds: float
    confidence: float

    def __post_init__(self) -> None:
        if self.label not in LABELS:
            raise ValueError(f"Rótulo inválido: {self.label}")
        if self.start_seconds < 0 or self.end_seconds <= self.start_seconds:
            raise ValueError("Intervalo temporal inválido")
        if not 0 <= self.confidence <= 1:
            raise ValueError("Confiança deve estar em [0, 1]")


def probabilities_to_segments(
    probabilities: np.ndarray,
    frame_starts_seconds: np.ndarray,
    frame_duration_seconds: float,
    thresholds: Mapping[str, float] | None = None,
) -> list[Segment]:
    """Converte probabilidades multilabel em intervalos independentes.

    Colunas são ``musica, voz, outro``. Segmentos de diferentes rótulos não
    são arbitrados entre si e, portanto, podem sobrepor-se.
    """
    probs = np.asarray(probabilities, dtype=np.float64)
    starts = np.asarray(frame_starts_seconds, dtype=np.float64)
    if probs.ndim != 2 or probs.shape[1] != len(LABELS):
        raise ValueError("probabilities deve ter forma [frames, 3]")
    if starts.shape != (probs.shape[0],) or frame_duration_seconds <= 0:
        raise ValueError("Tempos incompatíveis com as probabilidades")
    if not np.all(np.isfinite(probs)) or np.any((probs < 0) | (probs > 1)):
        raise ValueError("Probabilidades inválidas")
    limits = {label: 0.5 for label in LABELS}
    if thresholds:
        limits.update(thresholds)
    segments: list[Segment] = []
    for column, label in enumerate(LABELS):
        active = probs[:, column] >= limits[label]
        begin: int | None = None
        for index in range(active.size + 1):
            is_active = index < active.size and bool(active[index])
            if is_active and begin is None:
                begin = index
            if not is_active and begin is not None:
                last = index - 1
                confidence = float(probs[begin:index, column].mean())
                segments.append(
                    Segment(
                        label,
                        float(starts[begin]),
                        float(starts[last] + frame_duration_seconds),
                        confidence,
                    )
                )
                begin = None
    return sorted(segments, key=lambda item: (item.start_seconds, item.label))

