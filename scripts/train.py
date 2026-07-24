#!/usr/bin/env python3
from __future__ import annotations

import argparse

from nsl_audio.config import CorticalConfig
from nsl_audio.features import FeatureConfig
from nsl_audio.model import NSLDetectionModel
from nsl_audio.preparation import load_feature_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Treinar detetores multilabel NSL")
    parser.add_argument("--features", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--energy", type=float, default=0.95)
    parser.add_argument("--c", type=float, default=10.0)
    parser.add_argument(
        "--representation",
        choices=("signed_rate", "separate_direction"),
        default="signed_rate",
    )
    args = parser.parse_args()
    tensors, targets, metadata = load_feature_dataset(args.features)
    train = metadata["split"] == "train"
    if not train.any():
        raise ValueError("O dataset não contém amostras train")
    feature_config = FeatureConfig(cortical=CorticalConfig(representation=args.representation))
    model = NSLDetectionModel.fit(
        tensors[train], targets[train], feature_config, energy_threshold=args.energy, c=args.c
    )
    model.save(args.output)
    ranks = tuple(factor.shape[1] for factor in model.projector.factors_)
    print(f"amostras={int(train.sum())} ranks={ranks} modelo={args.output}")


if __name__ == "__main__":
    main()
