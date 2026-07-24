#!/usr/bin/env python3
from __future__ import annotations

import argparse

from nsl_audio.conventional import ConventionalDetectionModel, ConventionalFeatureConfig
from nsl_audio.preparation import load_feature_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Treinar baseline MFCC/log-mel")
    parser.add_argument("--features", required=True)
    parser.add_argument("--kind", choices=("mfcc", "logmel"), required=True)
    parser.add_argument("--c", type=float, default=10.0)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    features, targets, metadata = load_feature_dataset(args.features)
    train = metadata["split"] == "train"
    model = ConventionalDetectionModel.fit(
        features[train], targets[train], ConventionalFeatureConfig(kind=args.kind), args.c
    )
    model.save(args.output)
    print(f"kind={args.kind} amostras={int(train.sum())} features={features.shape[1]}")


if __name__ == "__main__":
    main()

