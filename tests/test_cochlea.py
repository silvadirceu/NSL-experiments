import numpy as np

from nsl_audio.cochlea import CochlearFilterBank, auditory_spectrogram, default_filterbank_path
from nsl_audio.config import CochlearConfig


def test_converted_filterbank_and_auditory_shape():
    path = default_filterbank_path()
    assert path.name == "aud24.npy"
    bank = CochlearFilterBank.from_npy(path)
    assert bank.coefficients.shape == (26, 129)
    assert bank.coefficients.dtype == np.complex128
    time = np.arange(800) / 8000
    signal = np.sin(2 * np.pi * 440 * time).astype(np.float32)
    auditory = auditory_spectrogram(signal, bank, CochlearConfig())
    assert auditory.shape == (13, 128)
    assert np.all(np.isfinite(auditory))

