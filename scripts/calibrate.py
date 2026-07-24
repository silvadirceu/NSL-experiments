#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json

from nsl_audio.calibration import optimize_thresholds
from nsl_audio.model import load_detection_model
from nsl_audio.preparation import load_feature_dataset
from nsl_audio.segments import LABELS


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrar thresholds no split validation")
    parser.add_argument("--features", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    tensors, targets, metadata = load_feature_dataset(args.features)
    validation = metadata["split"] == "validation"
    if not validation.any():
        raise ValueError("O dataset não contém amostras validation")
    model = load_detection_model(args.model)
    probabilities = model.predict_proba_tensors(tensors[validation])
    thresholds, scores = optimize_thresholds(targets[validation], probabilities)
    model.thresholds = thresholds
    model.save(args.output)
    result = {
        "validation_samples": int(validation.sum()),
        "thresholds": {label: float(thresholds[i]) for i, label in enumerate(LABELS)},
        "validation_f1": scores,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
