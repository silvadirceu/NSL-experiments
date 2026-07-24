import numpy as np
import soundfile as sf

from nsl_audio.mixtures import MixtureRecipe, MixtureSource, render_mixture


def test_recipe_targets_are_independent_and_render_is_finite(tmp_path):
    sample_rate = 8000
    time = np.arange(sample_rate) / sample_rate
    music_path = tmp_path / "music.wav"
    voice_path = tmp_path / "voice.wav"
    sf.write(music_path, np.sin(2 * np.pi * 220 * time), sample_rate)
    sf.write(voice_path, np.sin(2 * np.pi * 440 * time), sample_rate)
    recipe = MixtureRecipe(
        "mix-test",
        "train",
        1.0,
        (
            MixtureSource("musica", music_path, 0.0, 0.0),
            MixtureSource("voz", voice_path, 0.0, -5.0),
        ),
        42,
    )
    np.testing.assert_array_equal(recipe.targets, [1, 1, 0])
    mixture = render_mixture(recipe, sample_rate)
    assert mixture.shape == (sample_rate,)
    assert np.all(np.isfinite(mixture))
    assert np.max(np.abs(mixture)) <= 0.991


def test_recipe_rejects_duplicate_label(tmp_path):
    source = MixtureSource("voz", tmp_path / "a.wav", 0, 0)
    try:
        MixtureRecipe("bad", "train", 1, (source, source), 1)
    except ValueError as error:
        assert "máximo uma fonte" in str(error)
    else:
        raise AssertionError("Era esperado ValueError")

