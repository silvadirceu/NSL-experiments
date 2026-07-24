from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def unfold(tensor: np.ndarray, mode: int) -> np.ndarray:
    return np.reshape(np.moveaxis(tensor, mode, 0), (tensor.shape[mode], -1))


def mode_product(tensor: np.ndarray, matrix: np.ndarray, mode: int) -> np.ndarray:
    product = np.tensordot(matrix, tensor, axes=(1, mode))
    return np.moveaxis(product, 0, mode)


@dataclass
class HOSVDProjector:
    """TSVD por modo, generalizando ``software/hosvd/svd3.m``.

    A entrada de ``fit`` tem forma ``[amostra, ...modos de característica]``.
    O modo de amostra nunca é reduzido.
    """

    energy_threshold: float = 0.95
    max_ranks: tuple[int | None, ...] | None = None
    factors_: list[np.ndarray] = field(default_factory=list, init=False)
    input_shape_: tuple[int, ...] | None = field(default=None, init=False)

    def fit(self, samples: np.ndarray) -> "HOSVDProjector":
        value = np.asarray(samples)
        if value.ndim < 3 or value.shape[0] < 2:
            raise ValueError("Esperado [amostras, modo1, modo2, ...]")
        if not 0 < self.energy_threshold <= 1:
            raise ValueError("energy_threshold deve estar em (0, 1]")
        feature_modes = value.ndim - 1
        limits = self.max_ranks or (None,) * feature_modes
        if len(limits) != feature_modes:
            raise ValueError("max_ranks deve ter um item por modo de característica")
        self.factors_ = []
        self.input_shape_ = value.shape[1:]
        for mode, limit in enumerate(limits, start=1):
            matrix = unfold(value, mode)
            u, singular, _ = np.linalg.svd(matrix, full_matrices=False)
            energy = np.cumsum(singular**2) / np.sum(singular**2)
            rank = int(np.searchsorted(energy, self.energy_threshold) + 1)
            if limit is not None:
                rank = min(rank, limit)
            self.factors_.append(u[:, :rank])
        return self

    def transform(self, samples: np.ndarray) -> np.ndarray:
        if not self.factors_ or self.input_shape_ is None:
            raise RuntimeError("O projetor ainda não foi ajustado")
        value = np.asarray(samples)
        if value.shape[1:] != self.input_shape_:
            raise ValueError(f"Esperado [amostras, {self.input_shape_}], obtido {value.shape}")
        projected = value
        for mode, factor in enumerate(self.factors_, start=1):
            projected = mode_product(projected, factor.conj().T, mode)
        return projected.reshape(projected.shape[0], -1)

    def fit_transform(self, samples: np.ndarray) -> np.ndarray:
        return self.fit(samples).transform(samples)

