from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .audio import validate_audio
from .config import CochlearConfig


@dataclass(frozen=True)
class CochlearFilterBank:
    """Conteúdo de ``COCHBA`` do MATLAB: cabeçalho e coeficientes complexos."""

    coefficients: np.ndarray

    @classmethod
    def from_mat(cls, path: str | Path) -> "CochlearFilterBank":
        from scipy.io import loadmat

        data = loadmat(path)
        for key in ("COCHBA", "aud24"):
            if key in data:
                return cls(np.asarray(data[key]))
        candidates = [v for k, v in data.items() if not k.startswith("__") and v.ndim == 2]
        if len(candidates) != 1:
            raise ValueError(f"Não foi possível identificar COCHBA em {path}")
        return cls(np.asarray(candidates[0]))

    @classmethod
    def from_npy(cls, path: str | Path) -> "CochlearFilterBank":
        """Carrega a conversão segura de ``aud24.mat``, sem pickle."""
        return cls(np.load(path, allow_pickle=False))

    def __post_init__(self) -> None:
        value = np.asarray(self.coefficients)
        if value.ndim != 2 or value.shape[0] < 3 or value.shape[1] < 2:
            raise ValueError("Matriz COCHBA inválida")
        object.__setattr__(self, "coefficients", value)


def _sigmoid(value: np.ndarray, factor: float) -> np.ndarray:
    # Tradução de sigmoid.m. Para -2 e demais valores não especiais, é linear.
    if factor > 0:
        clipped = np.clip(-value / factor, -80.0, 80.0)
        return 1.0 / (1.0 + np.exp(clipped))
    if factor == 0:
        return (value > 0).astype(value.dtype)
    if factor == -1:
        return np.maximum(value, 0)
    if factor == -3:
        raise NotImplementedError("halfregu.m ainda não foi portado")
    return value


def auditory_spectrogram(
    signal: np.ndarray,
    filterbank: CochlearFilterBank,
    config: CochlearConfig = CochlearConfig(),
) -> np.ndarray:
    """Port de ``wav2aud.m``; saída ``[frames, canais-1]``."""
    from scipy.signal import lfilter

    x = validate_audio(signal).astype(np.float64)
    cochba = filterbank.coefficients
    _, channels = cochba.shape
    samples_per_ms = 2 ** (4 + config.octave_shift)
    frame_length = round(config.frame_ms * samples_per_ms)
    alpha = (
        np.exp(-1.0 / (config.integration_ms * samples_per_ms))
        if config.integration_ms
        else 0.0
    )
    beta = np.exp(-1.0 / (config.hair_cell_ms * samples_per_ms))
    frames = int(np.ceil(x.size / frame_length))
    padded = np.pad(x, (0, frames * frame_length - x.size))
    output = np.zeros((frames, channels - 1), dtype=np.float64)

    def channel_output(index: int) -> np.ndarray:
        order = int(round(float(np.real(cochba[0, index]))))
        b = np.real(cochba[1 : order + 2, index])
        a = np.imag(cochba[1 : order + 2, index])
        if not np.any(a):
            a = np.r_[1.0, np.zeros(max(0, order))]
        value = lfilter(b, a, padded)
        value = _sigmoid(value, config.nonlinear_factor)
        if config.nonlinear_factor != -2:
            value = lfilter([1.0], [1.0, -beta], value)
        return value

    higher = channel_output(channels - 1)
    for channel in range(channels - 2, -1, -1):
        current = channel_output(channel)
        inhibited = np.maximum(current - higher, 0.0)
        higher = current
        if alpha:
            integrated = lfilter([1.0], [1.0, -alpha], inhibited)
            output[:, channel] = integrated[frame_length - 1 :: frame_length][:frames]
        else:
            output[:, channel] = inhibited.reshape(frames, frame_length).mean(axis=1)
    return output.astype(np.float32)


def default_filterbank_path() -> Path:
    return Path(__file__).resolve().parents[2] / "software" / "nsltools" / "aud24.npy"
