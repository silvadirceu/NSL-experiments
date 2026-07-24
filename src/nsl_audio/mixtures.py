from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np

from .dataset import AUDIO_SUFFIXES
from .musan import MusanEntry
from .segments import LABELS


@dataclass(frozen=True)
class MixtureSource:
    label: str
    audio_path: Path
    offset_seconds: float
    gain_db: float

    def __post_init__(self) -> None:
        if self.label not in LABELS:
            raise ValueError(f"Rótulo inválido: {self.label}")
        if self.offset_seconds < 0 or not np.isfinite(self.gain_db):
            raise ValueError("Offset ou ganho inválido")


@dataclass(frozen=True)
class MixtureRecipe:
    mixture_id: str
    split: str
    duration_seconds: float
    sources: tuple[MixtureSource, ...]
    seed: int

    def __post_init__(self) -> None:
        if not self.mixture_id or self.split not in {"train", "validation", "test"}:
            raise ValueError("ID ou split inválido")
        if self.duration_seconds <= 0 or len(self.sources) < 2:
            raise ValueError("Mistura precisa de duração positiva e pelo menos duas fontes")
        if len({source.label for source in self.sources}) != len(self.sources):
            raise ValueError("Cada receita aceita no máximo uma fonte por rótulo")

    @property
    def targets(self) -> np.ndarray:
        result = np.zeros(len(LABELS), dtype=np.uint8)
        for source in self.sources:
            result[LABELS.index(source.label)] = 1
        return result


def generate_musan_mixtures(
    entries: Iterable[MusanEntry],
    count_per_combination_split: int,
    duration_seconds: float = 1.0,
    seed: int = 42,
    relative_gain_db: tuple[float, ...] = (-10, -5, 0, 5, 10),
) -> list[MixtureRecipe]:
    """Gera receitas usando somente fontes pertencentes ao mesmo split."""
    if count_per_combination_split <= 0 or duration_seconds <= 0:
        raise ValueError("Contagem e duração devem ser positivas")
    if not relative_gain_db:
        raise ValueError("A grade de ganhos não pode ser vazia")
    pools: dict[tuple[str, str], list[MusanEntry]] = {}
    for entry in entries:
        label = entry.recording.annotations[0].label
        pools.setdefault((entry.recording.split, label), []).append(entry)
    rng = np.random.default_rng(seed)
    combinations = (
        ("musica", "voz"),
        ("musica", "outro"),
        ("voz", "outro"),
        ("musica", "voz", "outro"),
    )
    recipes: list[MixtureRecipe] = []
    sequence = 0
    for split in ("train", "validation", "test"):
        for combination in combinations:
            missing = [label for label in combination if not pools.get((split, label))]
            if missing:
                raise ValueError(f"Split {split} sem fontes para {missing}")
            for _ in range(count_per_combination_split):
                sources: list[MixtureSource] = []
                for source_index, label in enumerate(combination):
                    pool = pools[(split, label)]
                    entry = pool[int(rng.integers(0, len(pool)))]
                    annotation = entry.recording.annotations[0]
                    maximum_offset = max(0.0, annotation.end_seconds - duration_seconds)
                    offset = float(rng.uniform(0.0, maximum_offset)) if maximum_offset else 0.0
                    gain = 0.0 if source_index == 0 else float(rng.choice(relative_gain_db))
                    sources.append(MixtureSource(label, entry.recording.audio_path, offset, gain))
                recipes.append(
                    MixtureRecipe(
                        mixture_id=f"mix-{sequence:07d}",
                        split=split,
                        duration_seconds=duration_seconds,
                        sources=tuple(sources),
                        seed=seed + sequence,
                    )
                )
                sequence += 1
    return recipes


def render_mixture(recipe: MixtureRecipe, sample_rate: int = 8_000) -> np.ndarray:
    """Renderiza fontes com RMS unitário, aplica ganhos e evita clipping."""
    import librosa

    sample_count = round(recipe.duration_seconds * sample_rate)
    components: list[np.ndarray] = []
    for source in recipe.sources:
        signal, _ = librosa.load(
            source.audio_path,
            sr=sample_rate,
            mono=True,
            offset=source.offset_seconds,
            duration=recipe.duration_seconds,
            dtype=np.float32,
            res_type="soxr_hq",
        )
        if signal.size < sample_count:
            signal = np.pad(signal, (0, sample_count - signal.size))
        else:
            signal = signal[:sample_count]
        signal = signal - signal.mean()
        rms = float(np.sqrt(np.mean(np.square(signal, dtype=np.float64))))
        if rms < 1e-8:
            raise ValueError(f"Fonte silenciosa na receita {recipe.mixture_id}: {source.audio_path}")
        components.append(signal / rms * 10 ** (source.gain_db / 20.0))
    mixture = np.sum(components, axis=0, dtype=np.float64)
    peak = float(np.max(np.abs(mixture)))
    if peak > 0.99:
        mixture *= 0.99 / peak
    return mixture.astype(np.float32)


def save_mixture_recipes(
    recipes: Iterable[MixtureRecipe], path: str | Path, dataset_root: str | Path
) -> None:
    root = Path(dataset_root).expanduser().resolve()
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for recipe in recipes:
            item = {
                "id": recipe.mixture_id,
                "split": recipe.split,
                "duration": recipe.duration_seconds,
                "seed": recipe.seed,
                "sources": [
                    {
                        "label": source.label,
                        "audio": source.audio_path.resolve().relative_to(root).as_posix(),
                        "offset": source.offset_seconds,
                        "gain_db": source.gain_db,
                    }
                    for source in recipe.sources
                ],
            }
            handle.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_mixture_recipes(
    path: str | Path, dataset_root: str | Path
) -> list[MixtureRecipe]:
    root = Path(dataset_root).expanduser().resolve()
    recipes: list[MixtureRecipe] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                sources = []
                for value in item["sources"]:
                    audio_path = (root / value["audio"]).resolve()
                    audio_path.relative_to(root)
                    if audio_path.suffix.lower() not in AUDIO_SUFFIXES:
                        raise ValueError("Extensão de áudio inválida")
                    sources.append(
                        MixtureSource(
                            value["label"],
                            audio_path,
                            float(value["offset"]),
                            float(value["gain_db"]),
                        )
                    )
                recipes.append(
                    MixtureRecipe(
                        item["id"],
                        item["split"],
                        float(item["duration"]),
                        tuple(sources),
                        int(item["seed"]),
                    )
                )
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
                raise ValueError(f"Receita inválida na linha {line_number}: {error}") from error
    return recipes


def extract_mixture_features(
    recipes: Iterable[MixtureRecipe], extractor: object
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Renderiza receitas e retorna o mesmo contrato NPZ dos dados puros."""
    tensors: list[np.ndarray] = []
    targets: list[np.ndarray] = []
    metadata: list[tuple[str, str, float, float]] = []
    sample_rate = extractor.config.cochlear.sample_rate
    for recipe in recipes:
        signal = render_mixture(recipe, sample_rate)
        tensors.append(extractor.transform_window(signal))
        targets.append(recipe.targets)
        metadata.append((recipe.mixture_id, recipe.split, 0.0, recipe.duration_seconds))
    if not tensors:
        raise ValueError("Nenhuma receita de mistura")
    metadata_dtype = np.dtype(
        [("recording_id", "U256"), ("split", "U10"), ("start", "f8"), ("end", "f8")]
    )
    return np.stack(tensors), np.stack(targets), np.asarray(metadata, dtype=metadata_dtype)

