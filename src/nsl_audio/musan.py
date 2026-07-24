from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import soundfile as sf

from .dataset import AUDIO_SUFFIXES, Annotation, Recording


@dataclass(frozen=True)
class MusanEntry:
    recording: Recording
    source: str
    group: str
    vocals: str | None = None
    genres: tuple[str, ...] = ()


def index_musan(
    root: str | Path,
    seed: int = 42,
    split_ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
    instrumental_only: bool = True,
) -> list[MusanEntry]:
    """Indexa MUSAN e atribui splits estáveis antes do janelamento.

    Para música, o grupo é o artista lido de ``ANNOTATIONS``. Para fala e
    ruído, o grupo mínimo disponível é o próprio arquivo. Músicas sem linha de
    anotação são excluídas quando ``instrumental_only=True``.
    """
    base = Path(root).expanduser().resolve()
    _validate_ratios(split_ratios)
    entries: list[MusanEntry] = []
    music_metadata = _music_annotations(base / "music")
    for top_level, label in (("music", "musica"), ("speech", "voz"), ("noise", "outro")):
        class_root = base / top_level
        if not class_root.is_dir():
            raise FileNotFoundError(class_root)
        for audio_path in sorted(
            path for path in class_root.rglob("*") if path.suffix.lower() in AUDIO_SUFFIXES
        ):
            relative = audio_path.relative_to(base)
            source = relative.parts[1]
            metadata = music_metadata.get(audio_path.stem) if label == "musica" else None
            if label == "musica":
                if metadata is None and instrumental_only:
                    continue
                vocals = metadata[1] if metadata else None
                if instrumental_only and vocals != "N":
                    continue
                genres = metadata[0] if metadata else ()
                artist = metadata[2] if metadata and metadata[2] else audio_path.stem
                group = f"music-artist:{artist.casefold()}"
            else:
                vocals = None
                genres = ()
                group = f"{top_level}-file:{audio_path.stem}"
            split = stable_split(group, seed, split_ratios)
            duration = float(sf.info(audio_path).duration)
            recording = Recording(
                recording_id=relative.with_suffix("").as_posix(),
                audio_path=audio_path,
                split=split,
                annotations=(Annotation(label, 0.0, duration),),
            )
            entries.append(MusanEntry(recording, source, group, vocals, genres))
    return entries


def stable_split(
    group: str,
    seed: int = 42,
    ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
) -> str:
    _validate_ratios(ratios)
    digest = hashlib.sha256(f"{seed}:{group}".encode("utf-8")).digest()
    value = int.from_bytes(digest[:8], "big") / 2**64
    if value < ratios[0]:
        return "train"
    if value < ratios[0] + ratios[1]:
        return "validation"
    return "test"


def save_musan_manifest(entries: Iterable[MusanEntry], path: str | Path, root: str | Path) -> None:
    base = Path(root).expanduser().resolve()
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for entry in entries:
            recording = entry.recording
            item = {
                "id": recording.recording_id,
                "audio": recording.audio_path.relative_to(base).as_posix(),
                "split": recording.split,
                "annotations": [
                    {"label": a.label, "start": a.start_seconds, "end": a.end_seconds}
                    for a in recording.annotations
                ],
                "metadata": {
                    "source": entry.source,
                    "group": entry.group,
                    "vocals": entry.vocals,
                    "genres": list(entry.genres),
                },
            }
            handle.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")


def summarize_musan(entries: Iterable[MusanEntry]) -> dict[str, object]:
    items = list(entries)
    by_label_split = Counter(
        (entry.recording.annotations[0].label, entry.recording.split) for entry in items
    )
    hours = Counter()
    for entry in items:
        annotation = entry.recording.annotations[0]
        hours[(annotation.label, entry.recording.split)] += annotation.end_seconds / 3600
    return {
        "recordings": len(items),
        "counts": {
            f"{label}/{split}": by_label_split[(label, split)]
            for label in ("musica", "voz", "outro")
            for split in ("train", "validation", "test")
        },
        "hours": {
            f"{label}/{split}": round(hours[(label, split)], 3)
            for label in ("musica", "voz", "outro")
            for split in ("train", "validation", "test")
        },
    }


def limit_per_label_split(entries: Iterable[MusanEntry], maximum: int) -> list[MusanEntry]:
    """Limita deterministicamente cada par classe/split para smoke tests."""
    if maximum <= 0:
        raise ValueError("maximum deve ser positivo")
    counts: Counter[tuple[str, str]] = Counter()
    selected: list[MusanEntry] = []
    for entry in entries:
        key = (entry.recording.annotations[0].label, entry.recording.split)
        if counts[key] < maximum:
            selected.append(entry)
            counts[key] += 1
    return selected


def _music_annotations(music_root: Path) -> dict[str, tuple[tuple[str, ...], str, str]]:
    metadata: dict[str, tuple[tuple[str, ...], str, str]] = {}
    for annotation_path in sorted(music_root.glob("*/ANNOTATIONS")):
        for line in annotation_path.read_text(encoding="utf-8", errors="replace").splitlines():
            fields = line.split()
            if len(fields) < 3:
                continue
            recording_id = fields[0]
            genres = tuple(item for item in fields[1].split(",") if item)
            vocals = fields[2].upper()
            artist = fields[3] if len(fields) > 3 else recording_id
            metadata[recording_id] = (genres, vocals, artist)
    return metadata


def _validate_ratios(ratios: tuple[float, float, float]) -> None:
    if len(ratios) != 3 or any(value <= 0 for value in ratios) or abs(sum(ratios) - 1) > 1e-9:
        raise ValueError("split_ratios deve conter três valores positivos que somam 1")
