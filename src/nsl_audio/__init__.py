"""Modelo auditivo espectrotemporal NSL em Python."""

from .config import CorticalConfig, CochlearConfig
from .classifier import MultilabelSVM
from .segments import LABELS, Segment, probabilities_to_segments
from .tensor import HOSVDProjector

__all__ = [
    "CochlearConfig",
    "CorticalConfig",
    "HOSVDProjector",
    "MultilabelSVM",
    "LABELS",
    "Segment",
    "probabilities_to_segments",
]
