"""Live HTTP + real models. Deletes the temporary session and personal audio afterward."""
import argparse
import json
import time
from pathlib import Path

import httpx
import numpy as np
from app.audio import wav_bytes

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://localhost:8000")
parser.add_argument("--audio", type=Path)
parser.add_argument("--output", type=Path, default=Path("artifacts/api-smoke.json"))
args = parser.parse_args()
with httpx.Client(base_url=args.url, timeout=30) as client:
    session_response = client.post("/api/v1/sessions")
    session_response.raise_for_status()
    client.headers["Authorization"] = "Bearer " + session_response.json()["token"]
    try:
        payload = args.audio.read_bytes() if args.audio else wav_bytes(np.random.default_rng(33).normal(0, 0.03, 32000).astype(np.float32))
        response = client.post("/api/v1/recordings", files={"file": (args.audio.name if args.audio else "noise.wav", payload, "audio/wav")}, data={"consent": "true"})
        response.raise_for_status()
        response = client.post("/api/v1/identifications", json={"recording_id": response.json()["id"]})
        response.raise_for_status()
        job = response.json()
        deadline = time.monotonic() + 180
        while job["state"] not in {"completed", "failed"} and time.monotonic() < deadline:
            time.sleep(2.5)
            response = client.get(f'/api/v1/identifications/{job["id"]}')
            response.raise_for_status()
            job = response.json()
        assert job["state"] == "completed", job
        assert job["result"]["confidence"] is None
        assert job["result"]["model"] == "yamnet-google-v1"
        assert client.get(f'/api/v1/recordings/{job["recording_id"]}/audio').status_code == 200
        assert any(row["id"] == job["id"] for row in client.get("/api/v1/identifications").json())
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"state": job["state"], "outcome": job["result"]["outcome"], "groups": job["result"]["groups"], "latency": job["result"]["latency_seconds"]}))
    finally:
        response = client.delete("/api/v1/session")
        response.raise_for_status()
