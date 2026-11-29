import numpy as np
import pytest
from app.audio import InvalidAudio, decode, segments, wav_bytes
from app.ml import compare_references, interpret
from app.sources import approved_license


@pytest.mark.parametrize("license_name,url", [
    ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    ("CC BY 3.0", "http://creativecommons.org/licenses/by/3.0/deed.en"),
])
def test_approved_licenses(license_name, url):
    assert approved_license(license_name, url)


@pytest.mark.parametrize("license_name,url", [
    ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
    ("CC BY-ND 4.0", "https://creativecommons.org/licenses/by-nd/4.0/"),
    ("CC BY 4.0", "https://evil.example/licenses/by/4.0/"),
    ("CC BY 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
    ("CC0", "https://creativecommons.org/licenses/by/4.0/"),
    ("CC BY", "https://creativecommons.org/licenses/by/4.0/"),
])
def test_policy_fails_closed(license_name, url):
    assert not approved_license(license_name, url)


def test_duration_and_silence():
    with pytest.raises(InvalidAudio):
        decode(wav_bytes(np.zeros(1600)), "short.wav")
    with pytest.raises(InvalidAudio):
        decode(wav_bytes(np.zeros(16000 * 61)), "long.wav")
    assert segments(np.zeros(16000)) == []
    audio = np.concatenate([np.ones(16000) * 0.1, np.zeros(32000), np.ones(16000) * 0.1])
    windows = segments(audio)
    assert len(windows) == 2
    assert windows[0][1] < windows[1][0]


def test_ambiguous_and_speech_rejected():
    labels = ["Bird", "Speech", "Wind"]
    assert interpret(np.array([0.15, 0.1, 0.8]), labels)["outcome"] == "unknown"
    assert interpret(np.array([0.3, 0.9, 0.1]), labels)["outcome"] == "unknown"
    assert interpret(np.array([0.9, 0.1, 0.1]), labels)["outcome"] == "partial"


def test_similarity_is_never_confidence():
    result = compare_references(np.array([1.0, 0]), [{"embedding": [1, 0], "reference_id": "test"}])
    assert result[0]["similarity"] == 1
    assert "confidence" not in result[0]
    assert result[0]["evidence_type"] == "uncalibrated_reference_similarity"
