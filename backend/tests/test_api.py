import time

from app.db import Recording, SessionLocal
from app.storage import Storage


def upload(client, auth, data):
    response = client.post("/api/v1/recordings", headers=auth,
        files={"file": ("recording.wav", data, "audio/wav")}, data={"consent": "true"})
    assert response.status_code == 201, response.text
    return response.json()


def test_consent_auth_and_spoofed_file(client, auth, audio_bytes):
    assert client.get("/api/v1/identifications").status_code == 401
    assert client.post("/api/v1/recordings", headers=auth,
        files={"file": ("ok.wav", audio_bytes)}).status_code == 400
    assert client.post("/api/v1/recordings", headers=auth, data={"consent": "true"},
        files={"file": ("fake.wav", b"<script>evil</script>", "audio/wav")}).status_code == 422


def test_ownership_and_actual_file_deletion(client, auth, audio_bytes):
    record = upload(client, auth, audio_bytes)
    other = {"Authorization": "Bearer " + client.post("/api/v1/sessions").json()["token"]}
    path = f'/api/v1/recordings/{record["id"]}'
    assert client.get(path + "/audio", headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    with SessionLocal() as db:
        key = db.get(Recording, record["id"]).object_key
    assert Storage().path(key).exists()
    assert client.delete(path, headers=auth).status_code == 204
    assert not Storage().path(key).exists()
    assert client.get(path + "/audio", headers=auth).status_code == 404


def test_upload_queue_history_unknown_and_deletion(client, auth, audio_bytes, monkeypatch):
    # Silence requires no neural inference. This tests actual job execution, not fake results.
    monkeypatch.setattr("app.main.model.ready", lambda: True)
    record = upload(client, auth, audio_bytes)
    response = client.post("/api/v1/identifications", headers=auth, json={"recording_id": record["id"]})
    assert response.status_code == 202
    job_id = response.json()["id"]
    for _ in range(100):
        job = client.get(f"/api/v1/identifications/{job_id}", headers=auth).json()
        if job["state"] in {"completed", "failed"}:
            break
        time.sleep(0.02)
    assert job["state"] == "completed", job
    assert job["result"]["outcome"] == "unknown"
    assert job["result"]["confidence"] is None
    assert job["result"]["model"] is None
    assert len(client.get("/api/v1/identifications", headers=auth).json()) == 1
    duplicate = client.post("/api/v1/identifications", headers=auth, json={"recording_id": record["id"]})
    assert duplicate.json()["id"] == job_id
    assert client.delete(f"/api/v1/identifications/{job_id}", headers=auth).status_code == 204
    assert client.get("/api/v1/identifications", headers=auth).json() == []


def test_session_erasure(client, auth, audio_bytes):
    upload(client, auth, audio_bytes)
    assert client.delete("/api/v1/session", headers=auth).status_code == 204
    assert client.get("/api/v1/identifications", headers=auth).status_code == 401


def test_missing_model_returns_503_without_simulation(client, auth, audio_bytes, monkeypatch):
    monkeypatch.setattr("app.main.model.ready", lambda: False)
    record = upload(client, auth, audio_bytes)
    response = client.post("/api/v1/identifications", headers=auth, json={"recording_id": record["id"]})
    assert response.status_code == 503
    assert client.get("/api/v1/identifications", headers=auth).json() == []


def test_oversized_body_rejected_before_parse(client, auth):
    response = client.post("/api/v1/recordings", headers={**auth, "Content-Length": str(22 * 1024**2)}, content=b"tiny")
    assert response.status_code == 413


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr("app.main.settings.requests_per_minute", 2)
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200
    response = client.get("/health")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
