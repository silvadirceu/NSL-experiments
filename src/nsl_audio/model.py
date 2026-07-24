from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .classifier import MultilabelSVM
from .features import FeatureConfig, NSLFeatureExtractor
from .segments import Segment, probabilities_to_segments
from .tensor import HOSVDProjector


@dataclass
class NSLDetectionModel:
    feature_config: FeatureConfig
    projector: HOSVDProjector
    classifier: MultilabelSVM
    thresholds: np.ndarray

    @classmethod
    def fit(
        cls,
        tensors: np.ndarray,
        targets: np.ndarray,
        feature_config: FeatureConfig = FeatureConfig(),
        energy_threshold: float = 0.95,
        max_ranks: tuple[int | None, ...] | None = None,
        c: float = 10.0,
    ) -> "NSLDetectionModel":
        values = np.asarray(tensors)
        labels = np.asarray(targets)
        expected_ndim = 4 if feature_config.cortical.representation == "signed_rate" else 5
        if values.ndim != expected_ndim:
            raise ValueError(
                f"Tensor incompatível com representation={feature_config.cortical.representation}"
            )
        projector = HOSVDProjector(energy_threshold, max_ranks)
        features = projector.fit_transform(values)
        classifier = MultilabelSVM(c=c).fit(features, labels)
        return cls(feature_config, projector, classifier, np.full(3, 0.5))

    def predict_proba_tensors(self, tensors: np.ndarray) -> np.ndarray:
        return self.classifier.predict_proba(self.projector.transform(tensors))

    def infer_audio(
        self,
        signal: np.ndarray,
        filterbank_path: str | Path | None = None,
    ) -> tuple[np.ndarray, np.ndarray, list[Segment]]:
        extractor = NSLFeatureExtractor(self.feature_config, filterbank_path)
        sample_rate = self.feature_config.cochlear.sample_rate
        window_samples = round(self.feature_config.window_seconds * sample_rate)
        hop_samples = round(self.feature_config.hop_seconds * sample_rate)
        starts_samples = list(range(0, max(1, signal.size), hop_samples))
        tensors: list[np.ndarray] = []
        valid_starts: list[int] = []
        for start in starts_samples:
            if start >= signal.size:
                break
            tensors.append(extractor.transform_window(signal[start : start + window_samples]))
            valid_starts.append(start)
            if start + window_samples >= signal.size:
                break
        probabilities = self.predict_proba_tensors(np.stack(tensors))
        starts = np.asarray(valid_starts, dtype=np.float64) / sample_rate
        segments = probabilities_to_segments(
            probabilities,
            starts,
            self.feature_config.window_seconds,
            {name: float(self.thresholds[index]) for index, name in enumerate(("musica", "voz", "outro"))},
        )
        return starts, probabilities, segments

    def save(self, path: str | Path) -> None:
        import joblib

        joblib.dump(self, path, compress=3)

    @classmethod
    def load(cls, path: str | Path) -> "NSLDetectionModel":
        import joblib

        value = joblib.load(path)
        if not isinstance(value, cls):
            raise TypeError("Artefato não contém NSLDetectionModel")
        return value


def load_detection_model(path: str | Path) -> object:
    """Carrega qualquer modelo do projeto com a interface de avaliação comum."""
    import joblib

    value = joblib.load(path)
    required = ("predict_proba_tensors", "thresholds", "save")
    if not all(hasattr(value, attribute) for attribute in required):
        raise TypeError("Artefato não implementa a interface de modelo de deteção")
    return value
