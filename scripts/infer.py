#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from nsl_audio.audio import load_audio
from nsl_audio.model import NSLDetectionModel


def main() -> None:
    parser = argparse.ArgumentParser(description="Detetar música, voz e outros")
    parser.add_argument("audio")
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    model = NSLDetectionModel.load(args.model)
    signal = load_audio(args.audio, model.feature_config.cochlear.sample_rate)
    _, _, segments = model.infer_audio(signal)
    print(json.dumps([asdict(segment) for segment in segments], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

