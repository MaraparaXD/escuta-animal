import numpy as np
import pytest
from app.ml import analyze, model, perch


@pytest.mark.inference
def test_real_yamnet_weights_and_embeddings():
    if not model.ready():
        pytest.skip("Execute escuta models-download")
    audio = np.random.default_rng(7).normal(0, 0.03, 16000).astype(np.float32)
    scores, vector = model.predict(audio)
    assert scores.shape == (521,)
    assert vector.shape == (1024,)
    assert np.isfinite(vector).all()
    result = analyze(audio, [])
    assert result["model"] == "yamnet-google-v1"
    assert result["confidence"] is None
    assert result["outcome"] == "unknown"


@pytest.mark.inference
def test_real_perch_cpu_outputs_only_taxonomy_mapped_names():
    if not perch.ready():
        pytest.skip("Execute escuta models-download")
    hypotheses = perch.predict(np.zeros(80000, dtype=np.float32))
    assert 0 < len(hypotheses) <= 3
    assert all(row["scientific_name"] in perch.names.values() for row in hypotheses)
    assert all(row["confidence"] is None and row["validated"] is False for row in hypotheses)
