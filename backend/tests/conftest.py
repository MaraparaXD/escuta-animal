import os
import tempfile
from pathlib import Path

# Configuration before importing app modules: tests never alter developer data.
TEST_ROOT = Path(tempfile.mkdtemp(prefix="escuta-tests-"))
os.environ["DATA_DIR"] = str(TEST_ROOT)
os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_ROOT / 'tests.db').as_posix()}"
os.environ["MODEL_ROOT"] = str(Path("data/models").resolve())
os.environ["REQUESTS_PER_MINUTE"] = "10000"

import numpy as np
import pytest
from app.audio import wav_bytes
from app.db import Base, engine
from app.main import app, requests
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    requests.clear()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth(client):
    token = client.post("/api/v1/sessions").json()["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def audio_bytes():
    return wav_bytes(np.zeros(16000, dtype=np.float32))
