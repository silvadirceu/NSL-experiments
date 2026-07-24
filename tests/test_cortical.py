import numpy as np

from nsl_audio.config import CorticalConfig
from nsl_audio.cortical import (
    aggregate_time,
    cortical_representation,
    signed_rates,
    spectral_transfer,
    temporal_transfer,
)


def test_transfers_are_finite_and_normalized():
    temporal = temporal_transfer(4, 64, 125)
    spectral = spectral_transfer(2, 64, 24)
    assert np.isclose(np.abs(temporal).max(), 1)
    assert np.all(np.isfinite(temporal))
    assert np.all(np.isfinite(spectral))


def test_cortical_shape_and_aggregation():
    rng = np.random.default_rng(7)
    auditory = rng.normal(size=(20, 16))
    config = CorticalConfig(rates_hz=(2, 4), scales_cyc_per_oct=(1, 2))
    cortical = cortical_representation(auditory, 125, config)
    assert cortical.shape == (20, 16, 4, 2)
    assert aggregate_time(cortical).shape == (16, 4, 2)
    np.testing.assert_array_equal(signed_rates(config.rates_hz), [-4, -2, 2, 4])


def test_separate_direction_remains_available_as_ablation():
    auditory = np.ones((12, 8))
    config = CorticalConfig(
        rates_hz=(2, 4),
        scales_cyc_per_oct=(1,),
        representation="separate_direction",
    )
    cortical = cortical_representation(auditory, 125, config)
    assert cortical.shape == (12, 8, 2, 1, 2)
    assert aggregate_time(cortical).shape == (8, 2, 1, 2)
