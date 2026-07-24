import numpy as np

from nsl_audio.calibration import optimize_thresholds


def test_optimize_thresholds_finds_independent_decisions():
    targets = np.array([[0, 0, 1], [0, 1, 0], [1, 0, 0], [1, 1, 0]], dtype=np.uint8)
    probabilities = np.array(
        [[0.2, 0.1, 0.6], [0.3, 0.4, 0.2], [0.4, 0.2, 0.1], [0.8, 0.7, 0.2]]
    )
    thresholds, scores = optimize_thresholds(
        targets, probabilities, grid=np.array([0.25, 0.35, 0.5, 0.65])
    )
    assert thresholds.shape == (3,)
    assert scores == {"musica": 1.0, "voz": 1.0, "outro": 1.0}
    assert len(set(thresholds)) > 1

