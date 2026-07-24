from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

import numpy as np

from .segments import LABELS

DEFAULT_DATASET_ROOT = Path("/Users/dirceusilva/Documents/BancoDados/NSL_Dataset")
AUDIO_SUFFIXES = {".wav", ".flac", ".ogg", ".mp3", ".m4a", ".aiff", ".aif"}
EVENT_DIRECTORY_ALIASES = {
    "musica": ("musica", "music", "mus"),
    "voz": ("voz", "speech", "voice"),
    "outro": ("outro", "other", "noise"),
}


@dataclass(frozen=True)
class Annotation:
    label: str
    start_seconds: float
    end_seconds: float

    def __post_init__(self) -> None:
        if self.label not in LABELS:
            raise ValueError(f"Rótulo inválido: {self.label}")
        if self.start_seconds < 0 or self.end_seconds <= self.start_seconds:
            raise ValueError("Intervalo de anotação inválido")


@dataclass(frozen=True)
class Recording:
    recording_id: str
    audio_path: Path
    split: str
    annotations: tuple[Annotation, ...]

    def __post_init__(self) -> None:
        if not self.recording_id or self.split not in {"train", "validation", "test"}:
            raise ValueError("recording_id ou split inválido")
        if not self.annotations:
            raise ValueError("A gravação precisa de pelo menos uma anotação")


def load_manifest(path: str | Path, dataset_root: str | Path = DEFAULT_DATASET_ROOT) -> list[Recording]:
    """Lê o manifesto JSONL canônico, comum aos dois formatos de dataset."""
    root = Path(dataset_root).expanduser().resolve()
    manifest = Path(path)
    recordings: list[Recording] = []
    with manifest.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                audio_path = _safe_audio_path(root, item["audio"])
                annotations = tuple(
                    Annotation(a["label"], float(a["start"]), float(a["end"]))
                    for a in item["annotations"]
                )
                recordings.append(
                    Recording(str(item["id"]), audio_path, str(item["split"]), annotations)
                )
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
                raise ValueError(f"Manifesto inválido na linha {line_number}: {error}") from error
    _validate_unique_ids(recordings)
    return recordings


def recordings_from_event_directories(
    dataset_root: str | Path = DEFAULT_DATASET_ROOT,
    split: str = "train",
) -> list[Recording]:
    """Indexa eventos completos, incluindo ``raiz/split/rótulo/arquivo``.

    A duração é obtida por ``librosa.get_duration``. Este adaptador permite
    migrar posteriormente para streams sem alterar treino ou avaliação. São
    aceites aliases como ``mus``/``music`` e ``speech``/``voice``.
    """
    import librosa

    root = Path(dataset_root).expanduser().resolve()
    recordings: list[Recording] = []
    split_roots = [(name, root / name) for name in ("train", "validation", "test") if (root / name).is_dir()]
    if not split_roots:
        split_roots = [(split, root)]
    for current_split, split_root in split_roots:
        for label in LABELS:
            for alias in EVENT_DIRECTORY_ALIASES[label]:
                directory = split_root / alias
                if not directory.exists():
                    continue
                paths = sorted(p for p in directory.rglob("*") if p.suffix.lower() in AUDIO_SUFFIXES)
                for audio_path in paths:
                    duration = float(librosa.get_duration(path=audio_path))
                    relative = audio_path.relative_to(root)
                    recordings.append(
                        Recording(
                            recording_id=relative.as_posix(),
                            audio_path=audio_path,
                            split=current_split,
                            annotations=(Annotation(label, 0.0, duration),),
                        )
                    )
    _validate_unique_ids(recordings)
    return recordings


def recordings_from_annotation_csv(
    path: str | Path,
    dataset_root: str | Path = DEFAULT_DATASET_ROOT,
) -> list[Recording]:
    """Lê streams no CSV: ``id,audio,split,label,start,end``.

    Várias linhas com o mesmo ``id`` formam uma gravação; intervalos e rótulos
    diferentes podem sobrepor-se livremente.
    """
    root = Path(dataset_root).expanduser().resolve()
    grouped: dict[str, tuple[Path, str, list[Annotation]]] = {}
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"id", "audio", "split", "label", "start", "end"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"CSV deve conter as colunas {sorted(required)}")
        for line_number, row in enumerate(reader, start=2):
            try:
                recording_id = row["id"]
                audio_path = _safe_audio_path(root, row["audio"])
                split = row["split"]
                annotation = Annotation(row["label"], float(row["start"]), float(row["end"]))
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"CSV inválido na linha {line_number}: {error}") from error
            if recording_id in grouped:
                old_path, old_split, annotations = grouped[recording_id]
                if old_path != audio_path or old_split != split:
                    raise ValueError(f"Metadados divergentes para id {recording_id}")
                annotations.append(annotation)
            else:
                grouped[recording_id] = (audio_path, split, [annotation])
    recordings = [
        Recording(key, value[0], value[1], tuple(value[2])) for key, value in grouped.items()
    ]
    _validate_unique_ids(recordings)
    return recordings


def iter_windows(
    duration_seconds: float,
    annotations: Iterable[Annotation],
    window_seconds: float = 1.0,
    hop_seconds: float = 0.25,
    minimum_overlap: float = 0.5,
) -> Iterator[tuple[float, float, np.ndarray]]:
    """Gera janelas e vetor multilabel por fração de sobreposição."""
    if duration_seconds <= 0 or window_seconds <= 0 or hop_seconds <= 0:
        raise ValueError("Durações devem ser positivas")
    if not 0 < minimum_overlap <= 1:
        raise ValueError("minimum_overlap deve estar em (0, 1]")
    items = tuple(annotations)
    start = 0.0
    epsilon = 1e-9
    while start < duration_seconds - epsilon:
        end = min(start + window_seconds, duration_seconds)
        actual_duration = end - start
        targets = np.zeros(len(LABELS), dtype=np.uint8)
        for annotation in items:
            overlap = max(0.0, min(end, annotation.end_seconds) - max(start, annotation.start_seconds))
            if overlap / actual_duration >= minimum_overlap:
                targets[LABELS.index(annotation.label)] = 1
        yield start, end, targets
        if end >= duration_seconds:
            break
        start += hop_seconds


def validate_recordings(recordings: Iterable[Recording], check_files: bool = True) -> None:
    items = list(recordings)
    _validate_unique_ids(items)
    for recording in items:
        if check_files and not recording.audio_path.is_file():
            raise FileNotFoundError(recording.audio_path)


def _safe_audio_path(root: Path, value: str) -> Path:
    candidate = (root / value).resolve() if not Path(value).is_absolute() else Path(value).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Áudio fora da raiz do dataset: {value}") from error
    if candidate.suffix.lower() not in AUDIO_SUFFIXES:
        raise ValueError(f"Extensão de áudio não suportada: {candidate.suffix}")
    return candidate


def _validate_unique_ids(recordings: Iterable[Recording]) -> None:
    seen: set[str] = set()
    for recording in recordings:
        if recording.recording_id in seen:
            raise ValueError(f"ID duplicado: {recording.recording_id}")
        seen.add(recording.recording_id)
