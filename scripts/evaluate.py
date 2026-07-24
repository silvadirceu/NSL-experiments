#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    hamming_loss,
)

from nsl_audio.model import load_detection_model
from nsl_audio.preparation import load_feature_dataset
from nsl_audio.segments import LABELS


def main() -> None:
    parser = argparse.ArgumentParser(description="Avaliar o modelo multilabel")
    parser.add_argument("--features", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--split", choices=("train", "validation", "test"), default="test")
    parser.add_argument("--output", help="Opcional: grava o relatório JSON")
    args = parser.parse_args()
    tensors, targets, metadata = load_feature_dataset(args.features)
    selected = metadata["split"] == args.split
    if not selected.any():
        raise ValueError(f"O dataset não contém amostras {args.split}")
    model = load_detection_model(args.model)
    probabilities = model.predict_proba_tensors(tensors[selected])
    predictions = (probabilities >= model.thresholds).astype(np.uint8)
    report = classification_report(
        targets[selected], predictions, target_names=LABELS, output_dict=True, zero_division=0
    )
    report["mAP"] = float(average_precision_score(targets[selected], probabilities, average="macro"))
    report["exact_match_accuracy"] = float(accuracy_score(targets[selected], predictions))
    report["hamming_loss"] = float(hamming_loss(targets[selected], predictions))
    combinations: dict[str, dict[str, float | int]] = {}
    selected_targets = targets[selected]
    for pattern in np.unique(selected_targets, axis=0):
        mask = np.all(selected_targets == pattern, axis=1)
        name = "+".join(label for label, active in zip(LABELS, pattern) if active) or "nenhum"
        combinations[name] = {
            "samples": int(mask.sum()),
            "exact_match_accuracy": float(accuracy_score(selected_targets[mask], predictions[mask])),
        }
    report["combinations"] = combinations
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        from pathlib import Path

        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(serialized + "\n", encoding="utf-8")
    print(serialized)


if __name__ == "__main__":
    main()
