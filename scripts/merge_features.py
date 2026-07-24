#!/usr/bin/env python3
from __future__ import annotations

import argparse

import numpy as np

from nsl_audio.preparation import load_feature_dataset, save_feature_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Unir datasets NPZ de características")
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    datasets = [load_feature_dataset(path) for path in args.inputs]
    tensor_shapes = {data[0].shape[1:] for data in datasets}
    if len(tensor_shapes) != 1:
        raise ValueError(f"Shapes incompatíveis: {tensor_shapes}")
    tensors = np.concatenate([data[0] for data in datasets])
    targets = np.concatenate([data[1] for data in datasets])
    metadata = np.concatenate([data[2] for data in datasets])
    keys = np.asarray(
        [
            f"{row['recording_id']}|{row['split']}|{row['start']:.9f}|{row['end']:.9f}"
            for row in metadata
        ]
    )
    if len(np.unique(keys)) != len(keys):
        raise ValueError("Janelas realmente duplicadas entre datasets")
    save_feature_dataset(args.output, tensors, targets, metadata)
    print(f"datasets={len(datasets)} janelas={len(targets)} shape={tensors.shape}")


if __name__ == "__main__":
    main()
