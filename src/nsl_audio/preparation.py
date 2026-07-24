from __future__ import annotations

from collections.abc import Iterable

import numpy as np

from .audio import load_audio
from .dataset import Recording, iter_windows
from .features import NSLFeatureExtractor


def extract_recordings(
    recordings: Iterable[Recording],
    extractor: NSLFeatureExtractor,
    minimum_overlap: float = 0.5,
    max_windows_per_recording: int | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extrai tensores, targets e metadados estruturados de gravações."""
    tensors: list[np.ndarray] = []
    targets: list[np.ndarray] = []
    metadata: list[tuple[str, str, float, float]] = []
    sample_rate = extractor.config.cochlear.sample_rate
    for recording in recordings:
        signal = load_audio(recording.audio_path, sample_rate)
        duration = signal.size / sample_rate
        windows = list(
            iter_windows(
                duration,
                recording.annotations,
                extractor.config.window_seconds,
                extractor.config.hop_seconds,
                minimum_overlap,
            )
        )
        if max_windows_per_recording is not None:
            if max_windows_per_recording <= 0:
                raise ValueError("max_windows_per_recording deve ser positivo")
            if len(windows) > max_windows_per_recording:
                indices = np.linspace(
                    0, len(windows) - 1, max_windows_per_recording, dtype=np.int64
                )
                windows = [windows[int(index)] for index in np.unique(indices)]
        for start, end, target in windows:
            first = round(start * sample_rate)
            last = round(end * sample_rate)
            tensors.append(extractor.transform_window(signal[first:last]))
            targets.append(target)
            metadata.append((recording.recording_id, recording.split, start, end))
    if not tensors:
        raise ValueError("Nenhuma janela foi extraída")
    metadata_dtype = np.dtype(
        [("recording_id", "U256"), ("split", "U10"), ("start", "f8"), ("end", "f8")]
    )
    return np.stack(tensors), np.stack(targets), np.asarray(metadata, dtype=metadata_dtype)


def save_feature_dataset(
    path: str,
    tensors: np.ndarray,
    targets: np.ndarray,
    metadata: np.ndarray,
) -> None:
    np.savez_compressed(path, tensors=tensors, targets=targets, metadata=metadata)


def load_feature_dataset(path: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    with np.load(path, allow_pickle=False) as data:
        return data["tensors"], data["targets"], data["metadata"]
