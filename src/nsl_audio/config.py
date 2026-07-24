from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CochlearConfig:
    """Parâmetros equivalentes a ``paras`` de ``wav2aud.m``."""

    sample_rate: int = 8_000
    frame_ms: float = 8.0
    integration_ms: float = 8.0
    nonlinear_factor: float = -2.0
    octave_shift: int = -1
    hair_cell_ms: float = 0.5

    def __post_init__(self) -> None:
        expected = int(16_000 * 2**self.octave_shift)
        if self.sample_rate != expected:
            raise ValueError(
                f"sample_rate deve ser {expected} para octave_shift={self.octave_shift}"
            )
        if self.frame_ms <= 0 or self.integration_ms < 0:
            raise ValueError("Tempos de frame/integração inválidos")


@dataclass(frozen=True)
class CorticalConfig:
    rates_hz: tuple[float, ...] = (1, 2, 4, 8, 16, 32)
    scales_cyc_per_oct: tuple[float, ...] = (0.5, 1, 2, 4, 8)
    channels_per_octave: float = 24.0
    representation: str = "signed_rate"

    def __post_init__(self) -> None:
        if not self.rates_hz or not self.scales_cyc_per_oct:
            raise ValueError("As grades de taxa e escala não podem ser vazias")
        if min(self.rates_hz) <= 0 or min(self.scales_cyc_per_oct) <= 0:
            raise ValueError("Taxas e escalas devem ser positivas")
        if self.representation not in {"signed_rate", "separate_direction"}:
            raise ValueError("representation deve ser signed_rate ou separate_direction")
