from __future__ import annotations

import numpy as np

from .config import CorticalConfig


def temporal_transfer(fc_hz: float, length: int, frame_rate_hz: float) -> np.ndarray:
    """Tradução de ``gen_cort.m`` (resposta complexa de lado único)."""
    if fc_hz <= 0 or length <= 0 or frame_rate_hz <= 0:
        raise ValueError("Parâmetros temporais devem ser positivos")
    t = np.arange(length, dtype=np.float64) / frame_rate_hz * fc_hz
    impulse = np.sin(2 * np.pi * t) * t**2 * np.exp(-3.5 * t) * fc_hz
    impulse -= impulse.mean()
    fft_value = np.fft.fft(impulse, 2 * length)[:length]
    magnitude = np.abs(fft_value)
    peak = magnitude.max()
    if peak:
        magnitude /= peak
    return magnitude * np.exp(1j * np.angle(fft_value))


def spectral_transfer(
    fc_cyc_per_oct: float, length: int, channels_per_octave: float
) -> np.ndarray:
    """Tradução do modo Gaussian de ``gen_corf.m``."""
    if fc_cyc_per_oct <= 0 or length <= 0 or channels_per_octave <= 0:
        raise ValueError("Parâmetros espectrais devem ser positivos")
    coordinate = (
        np.arange(length, dtype=np.float64)
        / length
        * channels_per_octave
        / 2.0
        / abs(fc_cyc_per_oct)
    )
    squared = coordinate**2
    return squared * np.exp(1.0 - squared)


def cortical_representation(
    auditory: np.ndarray,
    frame_rate_hz: float,
    config: CorticalConfig = CorticalConfig(),
) -> np.ndarray:
    """Representação ``[tempo, frequência, taxa_assinada, escala]``.

    Como no artigo e em ``aud2cor.m``, taxas negativas representam filtros
    upward e taxas positivas representam filtros downward. A direção não é um
    modo tensorial independente.
    """
    value = np.asarray(auditory, dtype=np.float64)
    if value.ndim != 2 or min(value.shape) == 0:
        raise ValueError("auditory deve ter forma [tempo, frequência]")
    time_size, frequency_size = value.shape
    n_fft = 2 ** int(np.ceil(np.log2(max(2, time_size)))) * 2
    f_fft = 2 ** int(np.ceil(np.log2(max(2, frequency_size)))) * 2
    spectrum = np.fft.fft2(value, s=(n_fft, f_fft))
    rate_count = len(config.rates_hz)
    if config.representation == "signed_rate":
        result_shape = (
            time_size,
            frequency_size,
            rate_count * 2,
            len(config.scales_cyc_per_oct),
        )
    else:
        result_shape = (
            time_size,
            frequency_size,
            rate_count,
            len(config.scales_cyc_per_oct),
            2,
        )
    result = np.empty(result_shape, dtype=np.complex64)
    half_n = n_fft // 2
    half_f = f_fft // 2
    for rate_index, rate in enumerate(config.rates_hz):
        positive = temporal_transfer(rate, half_n, frame_rate_hz)
        h_up = np.r_[positive, np.zeros(half_n)]
        h_down = np.r_[positive[0], np.conj(positive[:0:-1]), np.zeros(half_n)]
        h_down = h_down[:n_fft]
        if h_down.size < n_fft:
            h_down = np.pad(h_down, (0, n_fft - h_down.size))
        for scale_index, scale in enumerate(config.scales_cyc_per_oct):
            spatial_half = spectral_transfer(scale, half_f, config.channels_per_octave)
            spatial = np.r_[spatial_half, spatial_half[:0:-1]]
            spatial = np.pad(spatial[:f_fft], (0, max(0, f_fft - spatial.size)))
            for direction, temporal in enumerate((h_up, h_down)):
                filtered = np.fft.ifft2(spectrum * temporal[:, None] * spatial[None, :])
                response = filtered[:time_size, :frequency_size]
                if config.representation == "signed_rate":
                    # [-rate_max, ..., -rate_min, +rate_min, ..., +rate_max].
                    signed_index = (
                        rate_count - 1 - rate_index if direction == 0 else rate_count + rate_index
                    )
                    result[:, :, signed_index, scale_index] = response
                else:
                    result[:, :, rate_index, scale_index, direction] = response
    return result


def signed_rates(rates_hz: tuple[float, ...]) -> np.ndarray:
    """Retorna a convenção de taxa/direção usada no tensor cortical."""
    rates = np.asarray(rates_hz, dtype=np.float64)
    return np.concatenate((-rates[::-1], rates))


def aggregate_time(cortical: np.ndarray) -> np.ndarray:
    """Média das magnitudes, como no vetor de características do artigo."""
    value = np.asarray(cortical)
    if value.ndim not in {4, 5}:
        raise ValueError("Tensor cortical possui número de modos inválido")
    return np.abs(value).mean(axis=0).astype(np.float32)
