#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter

from nsl_audio.mixtures import generate_musan_mixtures, save_mixture_recipes
from nsl_audio.musan import index_musan


def main() -> None:
    parser = argparse.ArgumentParser(description="Gerar receitas multilabel MUSAN")
    parser.add_argument(
        "--dataset-root", default="/Users/dirceusilva/Documents/BancoDados/musan"
    )
    parser.add_argument("--output", default="artifacts/musan_mixtures.jsonl")
    parser.add_argument("--count-per-combination-split", type=int, default=100)
    parser.add_argument("--duration", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    entries = index_musan(args.dataset_root, seed=args.seed, instrumental_only=True)
    recipes = generate_musan_mixtures(
        entries,
        args.count_per_combination_split,
        duration_seconds=args.duration,
        seed=args.seed,
    )
    save_mixture_recipes(recipes, args.output, args.dataset_root)
    combinations = Counter(
        (recipe.split, "+".join(source.label for source in recipe.sources)) for recipe in recipes
    )
    print(f"receitas={len(recipes)}")
    for key, count in sorted(combinations.items()):
        print(f"{key[0]}/{key[1]}={count}")


if __name__ == "__main__":
    main()

