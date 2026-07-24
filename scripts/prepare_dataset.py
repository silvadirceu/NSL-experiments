#!/usr/bin/env python3
from __future__ import annotations

import argparse

from nsl_audio.dataset import (
    DEFAULT_DATASET_ROOT,
    load_manifest,
    recordings_from_annotation_csv,
    recordings_from_event_directories,
    validate_recordings,
)
from nsl_audio.features import NSLFeatureExtractor
from nsl_audio.config import CorticalConfig
from nsl_audio.features import FeatureConfig
from nsl_audio.preparation import extract_recordings, save_feature_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Preparar tensores NSL a partir do dataset")
    parser.add_argument("--dataset-root", default=str(DEFAULT_DATASET_ROOT))
    parser.add_argument("--format", choices=("events", "csv", "jsonl"), required=True)
    parser.add_argument("--annotations", help="CSV ou JSONL; omitido em --format events")
    parser.add_argument("--output", required=True, help="Arquivo .npz no workspace")
    parser.add_argument("--minimum-overlap", type=float, default=0.5)
    parser.add_argument(
        "--max-windows-per-recording",
        type=int,
        help="Amostra no máximo N janelas uniformemente por gravação",
    )
    parser.add_argument(
        "--representation",
        choices=("signed_rate", "separate_direction"),
        default="signed_rate",
    )
    args = parser.parse_args()
    if args.format == "events":
        recordings = recordings_from_event_directories(args.dataset_root)
    elif not args.annotations:
        parser.error("--annotations é obrigatório para csv/jsonl")
    elif args.format == "csv":
        recordings = recordings_from_annotation_csv(args.annotations, args.dataset_root)
    else:
        recordings = load_manifest(args.annotations, args.dataset_root)
    validate_recordings(recordings)
    feature_config = FeatureConfig(cortical=CorticalConfig(representation=args.representation))
    tensors, targets, metadata = extract_recordings(
        recordings,
        NSLFeatureExtractor(feature_config),
        args.minimum_overlap,
        args.max_windows_per_recording,
    )
    save_feature_dataset(args.output, tensors, targets, metadata)
    print(f"gravações={len(recordings)} janelas={len(targets)} shape={tensors.shape}")


if __name__ == "__main__":
    main()
