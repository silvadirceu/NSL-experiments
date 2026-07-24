import numpy as np

from nsl_audio.tensor import HOSVDProjector, mode_product, unfold


def test_unfold_and_mode_product_shapes():
    value = np.arange(24).reshape(2, 3, 4)
    assert unfold(value, 1).shape == (3, 8)
    assert mode_product(value, np.eye(3), 1).shape == value.shape
    np.testing.assert_allclose(mode_product(value, np.eye(3), 1), value)


def test_hosvd_reduces_each_feature_mode():
    rng = np.random.default_rng(4)
    samples = rng.normal(size=(12, 5, 4, 3))
    projector = HOSVDProjector(energy_threshold=0.8, max_ranks=(3, 2, 2))
    features = projector.fit_transform(samples)
    assert features.shape[0] == 12
    assert features.shape[1] <= 3 * 2 * 2

