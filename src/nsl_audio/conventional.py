from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np

from .audio import load_audio
from .classifier import MultilabelSVM
from .dataset import Recording, iter_windows
from .mixtures import MixtureRecipe, render_mixture


@dataclass(frozen=True)
class ConventionalFeatureConfig:
    kind: str = "mfcc"
    sample_rate: int = 8_000
    window_seconds: float = 1.0
    hop_seconds: float = 0.25
    n_mels: int = 64
    n_mfcc: int = 20
    fft_length: int = 256
    frame_hop: int = 64

    def __post_init__(self) -> None:
        if self.kind not in {"mfcc", "logmel"}:
            raise ValueError("kind deve ser mfcc ou logmel")


class ConventionalFeatureExtractor:
    def __init__(self, config: ConventionalFeatureConfig) -> None:
        self.config = config

    @property
    def feature_count(self) -> int:
        base = self.config.n_mfcc if self.config.kind == "mfcc" else self.config.n_mels
        return base * 2

    def transform_window(self, signal: np.ndarray) -> np.ndarray:
        import librosa

        expected = round(self.config.window_seconds * self.config.sample_rate)
        value = np.asarray(signal, dtype=np.float32)
        if value.size < expected:
            value = np.pad(value, (0, expected - value.size))
        else:
            value = value[:expected]
        mel = librosa.feature.melspectrogram(
            y=value,
            sr=self.config.sample_rate,
            n_fft=self.config.fft_length,
            hop_length=self.config.frame_hop,
            n_mels=self.config.n_mels,
            power=2.0,
        )
        logmel = librosa.power_to_db(mel, ref=1.0)
        frames = (
            librosa.feature.mfcc(S=logmel, n_mfcc=self.config.n_mfcc)
            if self.config.kind == "mfcc"
            else logmel
        )
        return np.concatenate((frames.mean(axis=1), frames.std(axis=1))).astype(np.float32)


@dataclass
class ConventionalDetectionModel:
    feature_config: ConventionalFeatureConfig
    classifier: MultilabelSVM
    thresholds: np.ndarray

    @classmethod
    def fit(
        cls,
        features: np.ndarray,
        targets: np.ndarray,
        config: ConventionalFeatureConfig,
        c: float = 10.0,
    ) -> "ConventionalDetectionModel":
        classifier = MultilabelSVM(c=c).fit(features, targets)
        return cls(config, classifier, np.full(3, 0.5))

    def predict_proba_tensors(self, features: np.ndarray) -> np.ndarray:
        # Nome mantido para compartilhar calibração/avaliação com o modelo NSL.
        return self.classifier.predict_proba(features)

    def save(self, path: str | Path) -> None:
        import joblib

        joblib.dump(self, path, compress=3)


def extract_conventional_recordings(
    recordings: Iterable[Recording],
    extractor: ConventionalFeatureExtractor,
    max_windows_per_recording: int = 2,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    features: list[np.ndarray] = []
    targets: list[np.ndarray] = []
    metadata: list[tuple[str, str, float, float]] = []
    sr = extractor.config.sample_rate
    for recording in recordings:
        signal = load_audio(recording.audio_path, sr)
        windows = list(
            iter_windows(
                signal.size / sr,
                recording.annotations,
                extractor.config.window_seconds,
                extractor.config.hop_seconds,
            )
        )
        if len(windows) > max_windows_per_recording:
            indices = np.linspace(0, len(windows) - 1, max_windows_per_recording, dtype=np.int64)
            windows = [windows[int(index)] for index in np.unique(indices)]
        for start, end, target in windows:
            features.append(extractor.transform_window(signal[round(start * sr) : round(end * sr)]))
            targets.append(target)
            metadata.append((recording.recording_id, recording.split, start, end))
    return np.stack(features), np.stack(targets), _metadata(metadata)


def extract_conventional_mixtures(
    recipes: Iterable[MixtureRecipe], extractor: ConventionalFeatureExtractor
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    features: list[np.ndarray] = []
    targets: list[np.ndarray] = []
    metadata: list[tuple[str, str, float, float]] = []
    for recipe in recipes:
        signal = render_mixture(recipe, extractor.config.sample_rate)
        features.append(extractor.transform_window(signal))
        targets.append(recipe.targets)
        metadata.append((recipe.mixture_id, recipe.split, 0.0, recipe.duration_seconds))
    return np.stack(features), np.stack(targets), _metadata(metadata)


def _metadata(values: list[tuple[str, str, float, float]]) -> np.ndarray:
    dtype = np.dtype(
        [("recording_id", "U256"), ("split", "U10"), ("start", "f8"), ("end", "f8")]
    )
    return np.asarray(values, dtype=dtype)

