from pathlib import Path

from nsl_audio.musan import limit_per_label_split, stable_split


def test_stable_split_is_reproducible_and_group_safe():
    first = stable_split("music-artist:test", seed=42)
    assert first == stable_split("music-artist:test", seed=42)
    assert first in {"train", "validation", "test"}


def test_limit_per_label_split_rejects_invalid_limit():
    try:
        limit_per_label_split([], 0)
    except ValueError as error:
        assert "positivo" in str(error)
    else:
        raise AssertionError("Era esperado ValueError")

