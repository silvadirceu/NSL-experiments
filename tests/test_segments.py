import numpy as np

from nsl_audio.segments import probabilities_to_segments


def test_voice_and_music_segments_overlap_without_combined_label():
    probabilities = np.array(
        [
            [0.9, 0.1, 0.1],
            [0.9, 0.8, 0.1],
            [0.8, 0.9, 0.1],
            [0.1, 0.9, 0.8],
        ]
    )
    segments = probabilities_to_segments(probabilities, np.arange(4) * 0.5, 0.5)
    assert {segment.label for segment in segments} == {"musica", "voz", "outro"}
    music = next(segment for segment in segments if segment.label == "musica")
    voice = next(segment for segment in segments if segment.label == "voz")
    assert music.start_seconds < voice.end_seconds
    assert voice.start_seconds < music.end_seconds
    assert all(segment.label != "voz+musica" for segment in segments)

