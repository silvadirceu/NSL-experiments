#!/usr/bin/env python3
from __future__ import annotations

import argparse

from nsl_audio.config import CorticalConfig
from nsl_audio.features import FeatureConfig, NSLFeatureExtractor
from nsl_audio.mixtures import extract_mixture_features, load_mixture_recipes
from nsl_audio.preparation import save_feature_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Extrair tensores de receitas de mistura")
    parser.add_argument(
        "--dataset-root", default="/Users/dirceusilva/Documents/BancoDados/musan"
    )
    parser.add_argument("--recipes", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--representation",
        choices=("signed_rate", "separate_direction"),
        default="signed_rate",
    )
    args = parser.parse_args()
    recipes = load_mixture_recipes(args.recipes, args.dataset_root)
    config = FeatureConfig(cortical=CorticalConfig(representation=args.representation))
    tensors, targets, metadata = extract_mixture_features(recipes, NSLFeatureExtractor(config))
    save_feature_dataset(args.output, tensors, targets, metadata)
    print(f"receitas={len(recipes)} janelas={len(targets)} shape={tensors.shape}")


if __name__ == "__main__":
    main()
