#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json

from nsl_audio.musan import (
    index_musan,
    limit_per_label_split,
    save_musan_manifest,
    summarize_musan,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Criar manifesto reproduzível do MUSAN")
    parser.add_argument(
        "--dataset-root", default="/Users/dirceusilva/Documents/BancoDados/musan"
    )
    parser.add_argument("--output", default="artifacts/musan_manifest.jsonl")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--include-vocal-music",
        action="store_true",
        help="Inclui música Y/desconhecida; não recomendado para conjunto puro",
    )
    parser.add_argument(
        "--max-per-label-split",
        type=int,
        help="Limite determinístico para criar um manifesto de smoke test",
    )
    args = parser.parse_args()
    entries = index_musan(
        args.dataset_root, seed=args.seed, instrumental_only=not args.include_vocal_music
    )
    if args.max_per_label_split:
        entries = limit_per_label_split(entries, args.max_per_label_split)
    save_musan_manifest(entries, args.output, args.dataset_root)
    print(json.dumps(summarize_musan(entries), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
