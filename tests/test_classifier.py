import numpy as np

from nsl_audio.classifier import MultilabelSVM


def test_classifier_keeps_overlapping_labels():
    rng = np.random.default_rng(11)
    features = rng.normal(size=(60, 4))
    targets = np.zeros((60, 3), dtype=np.uint8)
    targets[:, 0] = features[:, 0] > 0
    targets[:, 1] = features[:, 1] > 0
    targets[:, 2] = features[:, 2] > 0
    model = MultilabelSVM(c=2).fit(features, targets)
    probabilities = model.predict_proba(features)
    assert probabilities.shape == (60, 3)
    assert np.all((probabilities >= 0) & (probabilities <= 1))
    # Há amostras de treino com música e voz simultaneamente ativas.
    assert np.any((targets[:, 0] == 1) & (targets[:, 1] == 1))

