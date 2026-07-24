from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .cochlea import CochlearFilterBank, auditory_spectrogram, default_filterbank_path
from .config import CochlearConfig, CorticalConfig
from .cortical import aggregate_time, cortical_representation


@dataclass(frozen=True)
class FeatureConfig:
    cochlear: CochlearConfig = CochlearConfig()
    cortical: CorticalConfig = CorticalConfig()
    window_seconds: float = 1.0
    hop_seconds: float = 0.25

    def __post_init__(self) -> None:
        if self.window_seconds <= 0 or self.hop_seconds <= 0:
            raise ValueError("Janela e hop devem ser positivos")


class NSLFeatureExtractor:
    """Encapsula a tradução MATLAB e reutiliza o banco coclear carregado."""

    def __init__(
        self,
        config: FeatureConfig = FeatureConfig(),
        filterbank_path: str | Path | None = None,
    ) -> None:
        self.config = config
        path = Path(filterbank_path) if filterbank_path else default_filterbank_path()
        self.filterbank_path = path
        self.filterbank = (
            CochlearFilterBank.from_npy(path)
            if path.suffix.lower() == ".npy"
            else CochlearFilterBank.from_mat(path)
        )

    @property
    def tensor_shape(self) -> tuple[int, ...]:
        channels = self.filterbank.coefficients.shape[1] - 1
        if self.config.cortical.representation == "signed_rate":
            return (
                channels,
                len(self.config.cortical.rates_hz) * 2,
                len(self.config.cortical.scales_cyc_per_oct),
            )
        return (
            channels,
            len(self.config.cortical.rates_hz),
            len(self.config.cortical.scales_cyc_per_oct),
            2,
        )

    def transform_window(self, signal: np.ndarray) -> np.ndarray:
        expected = round(self.config.window_seconds * self.config.cochlear.sample_rate)
        value = np.asarray(signal, dtype=np.float32)
        if value.ndim != 1 or value.size == 0:
            raise ValueError("Janela de áudio inválida")
        if value.size < expected:
            value = np.pad(value, (0, expected - value.size))
        elif value.size > expected:
            value = value[:expected]
        auditory = auditory_spectrogram(value, self.filterbank, self.config.cochlear)
        frame_rate = 1000.0 / self.config.cochlear.frame_ms
        cortical = cortical_representation(auditory, frame_rate, self.config.cortical)
        return aggregate_time(cortical)
