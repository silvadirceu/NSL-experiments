from __future__ import annotations

from pathlib import Path

import numpy as np


def load_audio(path: str | Path, sample_rate: int = 8_000) -> np.ndarray:
    """Carrega mono e faz resampling com librosa, retornando ``float32``."""
    import librosa

    signal, _ = librosa.load(path, sr=sample_rate, mono=True, dtype=np.float32)
    return validate_audio(signal)


def resample_audio(signal: np.ndarray, original_sr: int, target_sr: int) -> np.ndarray:
    import librosa

    signal = validate_audio(signal)
    if original_sr == target_sr:
        return signal
    return librosa.resample(
        signal, orig_sr=original_sr, target_sr=target_sr, res_type="soxr_hq"
    ).astype(np.float32, copy=False)


def validate_audio(signal: np.ndarray) -> np.ndarray:
    value = np.asarray(signal, dtype=np.float32)
    if value.ndim != 1:
        raise ValueError("O áudio deve ser mono e unidimensional")
    if value.size == 0:
        raise ValueError("O áudio não pode ser vazio")
    if not np.all(np.isfinite(value)):
        raise ValueError("O áudio contém NaN ou infinito")
    return np.ascontiguousarray(value)


def log_mel_baseline(
    signal: np.ndarray,
    sample_rate: int,
    n_mels: int = 64,
    hop_length: int = 128,
) -> np.ndarray:
    """Baseline explícito; não substitui o espectrograma coclear NSL."""
    import librosa

    signal = validate_audio(signal)
    power = librosa.feature.melspectrogram(
        y=signal, sr=sample_rate, n_mels=n_mels, hop_length=hop_length, power=2.0
    )
    return librosa.power_to_db(power, ref=np.max).T.astype(np.float32)

