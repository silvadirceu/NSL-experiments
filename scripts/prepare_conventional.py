#!/usr/bin/env python3
from __future__ import annotations

import argparse

import numpy as np

from nsl_audio.conventional import (
    ConventionalFeatureConfig,
    ConventionalFeatureExtractor,
    extract_conventional_mixtures,
    extract_conventional_recordings,
)
from nsl_audio.dataset import load_manifest
from nsl_audio.mixtures import load_mixture_recipes
from nsl_audio.preparation import save_feature_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Preparar baseline MFCC/log-mel")
    parser.add_argument(
        "--dataset-root", default="/Users/dirceusilva/Documents/BancoDados/musan"
    )
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--mixtures", required=True)
    parser.add_argument("--kind", choices=("mfcc", "logmel"), required=True)
    parser.add_argument("--max-windows-per-recording", type=int, default=2)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    extractor = ConventionalFeatureExtractor(ConventionalFeatureConfig(kind=args.kind))
    pure = extract_conventional_recordings(
        load_manifest(args.manifest, args.dataset_root),
        extractor,
        args.max_windows_per_recording,
    )
    mixed = extract_conventional_mixtures(
        load_mixture_recipes(args.mixtures, args.dataset_root), extractor
    )
    features = np.concatenate((pure[0], mixed[0]))
    targets = np.concatenate((pure[1], mixed[1]))
    metadata = np.concatenate((pure[2], mixed[2]))
    save_feature_dataset(args.output, features, targets, metadata)
    print(f"kind={args.kind} janelas={len(targets)} shape={features.shape}")


if __name__ == "__main__":
    main()

