import json

import numpy as np

from nsl_audio.dataset import (
    Annotation,
    iter_windows,
    load_manifest,
    recordings_from_annotation_csv,
    recordings_from_event_directories,
)


def test_stream_csv_preserves_overlapping_annotations(tmp_path):
    root = tmp_path / "dataset"
    (root / "streams").mkdir(parents=True)
    csv_path = tmp_path / "annotations.csv"
    csv_path.write_text(
        "id,audio,split,label,start,end\n"
        "s1,streams/s1.wav,train,musica,0,2\n"
        "s1,streams/s1.wav,train,voz,0.5,1.5\n",
        encoding="utf-8",
    )
    recordings = recordings_from_annotation_csv(csv_path, root)
    assert len(recordings) == 1
    assert {item.label for item in recordings[0].annotations} == {"musica", "voz"}
    windows = list(iter_windows(2, recordings[0].annotations, 1, 0.5, 0.5))
    # Janela [0.5, 1.5]: música e voz estão ambas ativas.
    np.testing.assert_array_equal(windows[1][2], [1, 1, 0])


def test_jsonl_manifest_uses_paths_inside_dataset(tmp_path):
    root = tmp_path / "dataset"
    root.mkdir()
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {
                "id": "r1",
                "audio": "r1.wav",
                "split": "test",
                "annotations": [{"label": "outro", "start": 0, "end": 1}],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    recording = load_manifest(manifest, root)[0]
    assert recording.audio_path == root / "r1.wav"


def test_event_directories_accept_real_dataset_aliases_and_splits(tmp_path):
    import soundfile as sf

    root = tmp_path / "dataset"
    (root / "train" / "mus").mkdir(parents=True)
    (root / "test" / "speech").mkdir(parents=True)
    audio = np.zeros(800, dtype=np.float32)
    sf.write(root / "train" / "mus" / "m.wav", audio, 8000)
    sf.write(root / "test" / "speech" / "v.wav", audio, 8000)
    recordings = recordings_from_event_directories(root)
    assert {(r.split, r.annotations[0].label) for r in recordings} == {
        ("train", "musica"),
        ("test", "voz"),
    }
