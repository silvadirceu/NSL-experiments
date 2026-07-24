import numpy as np

from nsl_audio.conventional import ConventionalFeatureConfig, ConventionalFeatureExtractor


def test_mfcc_and_logmel_feature_shapes_are_fixed():
    signal = np.sin(2 * np.pi * 440 * np.arange(8000) / 8000).astype(np.float32)
    mfcc = ConventionalFeatureExtractor(ConventionalFeatureConfig(kind="mfcc"))
    logmel = ConventionalFeatureExtractor(ConventionalFeatureConfig(kind="logmel"))
    assert mfcc.transform_window(signal).shape == (40,)
    assert logmel.transform_window(signal).shape == (128,)
    assert np.all(np.isfinite(mfcc.transform_window(signal)))
