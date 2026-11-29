import pytest
from app.evaluation import validate_manifest


def test_original_recording_cannot_cross_splits(tmp_path):
    (tmp_path / "a.wav").write_bytes(b"different-a")
    (tmp_path / "b.wav").write_bytes(b"different-b")
    rows = [{"split": "reference", "origin_group": "original-1", "audio_path": "a.wav"},
            {"split": "test", "origin_group": "original-1", "audio_path": "b.wav"}]
    with pytest.raises(ValueError, match="Vazamento"):
        validate_manifest(rows, tmp_path)


def test_identical_content_cannot_cross_splits(tmp_path):
    (tmp_path / "a.wav").write_bytes(b"same")
    (tmp_path / "b.wav").write_bytes(b"same")
    rows = [{"split": "reference", "origin_group": "one", "audio_path": "a.wav"},
            {"split": "test", "origin_group": "two", "audio_path": "b.wav"}]
    with pytest.raises(ValueError, match="conteúdo"):
        validate_manifest(rows, tmp_path)
