import csv
import hashlib
import json
import os
import re
import sqlite3
import tarfile
import tempfile
import threading
import time
import zlib
from pathlib import Path

import httpx
import numpy as np

from .audio import SAMPLE_RATE, resample, segments
from .config import get_settings

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")

MODELS = {
    "yamnet": {
        "url": "https://www.kaggle.com/api/v1/models/google/yamnet/tensorFlow2/yamnet/1/download",
        "source": "https://www.kaggle.com/models/google/yamnet/tensorFlow2/yamnet/1",
        "license": "Apache-2.0",
        "expected_sha256": "b80da2a1a56926fb0767205051a200dd7b3beaf3ea1ea126c42a53943996e5e0",
    },
    "perch": {
        "url": "https://www.kaggle.com/api/v1/models/google/bird-vocalization-classifier/tensorFlow2/bird-vocalization-classifier/8/download",
        "source": "https://www.kaggle.com/models/google/bird-vocalization-classifier/tensorFlow2/bird-vocalization-classifier/8",
        "license": "Apache-2.0",
        "expected_sha256": "e58f0d9e73c34c4762f4c73d60716ebd0f26b61f35d9335a1141f7868f41d574",
    },
}

# AudioSet labels describe events, not necessarily taxa; only explicit animal labels route.
GROUPS = {
    "Bird": "Aves", "Bird vocalization, bird call, bird song": "Aves",
    "Chirp, tweet": "Aves", "Squawk": "Aves", "Pigeon, dove": "Aves",
    "Crow": "Aves", "Owl": "Aves", "Hoot": "Aves", "Coo": "Aves",
    "Frog": "Anfíbios", "Croak": "Anfíbios", "Insect": "Insetos",
    "Cricket": "Insetos", "Mosquito": "Insetos", "Fly, housefly": "Insetos",
    "Bee, wasp, etc.": "Insetos", "Dog": "Mamíferos terrestres", "Bark": "Mamíferos terrestres",
    "Cat": "Mamíferos terrestres", "Meow": "Mamíferos terrestres",
    "Howl": "Mamíferos terrestres", "Whimper (dog)": "Mamíferos terrestres",
    "Livestock, farm animals, working animals": "Mamíferos terrestres",
    "Horse": "Mamíferos terrestres", "Cattle, bovinae": "Mamíferos terrestres",
    "Pig": "Mamíferos terrestres", "Sheep": "Mamíferos terrestres",
    "Goat": "Mamíferos terrestres", "Rodents, rats, mice": "Mamíferos terrestres",
    "Roar": "Mamíferos terrestres", "Whale vocalization": "Mamíferos marinhos",
}


def download_model(name: str = "yamnet") -> dict:
    config = MODELS[name]
    target = get_settings().model_dir / name
    target.mkdir(parents=True, exist_ok=True)
    license_path = Path(__file__).parent / "data" / "APACHE-2.0.txt"
    if license_path.exists():
        (target / "LICENSE.txt").write_bytes(license_path.read_bytes())
    if (target / "manifest.json").exists():
        if name == "perch" and not (target / "scientific_names.json").exists():
            prepare_taxonomy()
        return json.loads((target / "manifest.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "model.tar.gz"
        digest = hashlib.sha256()
        with httpx.stream("GET", config["url"], follow_redirects=True, timeout=120) as response:
            response.raise_for_status()
            with archive.open("wb") as out:
                size = 0
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > 600 * 1024**2:
                        raise ValueError("Artefato de modelo excede o limite")
                    digest.update(chunk)
                    out.write(chunk)
        if config.get("expected_sha256") and digest.hexdigest() != config["expected_sha256"]:
            raise ValueError("SHA256 do modelo difere do artefato auditado")
        with tarfile.open(archive) as bundle:
            members = bundle.getmembers()
            if sum(m.size for m in members) > 1500 * 1024**2:
                raise ValueError("Modelo descompactado excede o limite")
            for member in members:
                if not (target / member.name).resolve().is_relative_to(target.resolve()):
                    raise ValueError("Caminho inseguro no modelo")
                if member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                    raise ValueError("Tipo de arquivo não permitido")
            bundle.extractall(target, filter="data")
    manifest = {**config, "sha256": digest.hexdigest(), "downloaded_at": time.time()}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    if name == "perch":
        prepare_taxonomy()
    return manifest


TAXONOMY_COMMIT = "379704149b8f22771d4cb89f06d43e584c48411e"
TAXONOMY_URL = f"https://raw.githubusercontent.com/google-research/perch-hoplite/{TAXONOMY_COMMIT}/perch_hoplite/taxonomy/taxonomy_database.sqlite"


def prepare_taxonomy():
    """Derive scientific names from the versioned official Hoplite crosswalk."""
    folder = get_settings().model_dir
    database = folder / "taxonomy.sqlite"
    if not database.exists():
        response = httpx.get(TAXONOMY_URL, timeout=120)
        response.raise_for_status()
        database.write_bytes(response.content)
    if hashlib.sha256(database.read_bytes()).hexdigest() != "1f5362fb80c4e00361d2b5be21c24c5afd7b97bb4be653be5fff46d7b999547a":
        raise ValueError("Taxonomia difere do artefato auditado")
    def deserialize(blob):
        raw = zlib.decompress(blob)
        return np.frombuffer(raw[1:], dtype=[np.uint8, np.uint16, np.uint32][raw[0]])
    with sqlite3.connect(f"file:{database.as_posix()}?mode=ro", uri=True) as db:
        def mapping(name):
            row = db.execute("SELECT source_uids, target_uids FROM mappings WHERE name=?", (name,)).fetchone()
            source, target = map(deserialize, row)
            result = {}
            for a, b in zip(source, target, strict=True):
                first = db.execute("SELECT value FROM strings WHERE uid=?", (int(a),)).fetchone()[0]
                second = db.execute("SELECT value FROM strings WHERE uid=?", (int(b),)).fetchone()[0]
                result[first] = second
            return result
        code_species = mapping("ebird2021_to_species")
        name_codes = mapping("ebird2021_clements_to_species")
    code_names: dict[str, list[str]] = {}
    for name, code in name_codes.items():
        if re.fullmatch(r"[a-z]+ [a-z]+", name):
            code_names.setdefault(code, []).append(name.capitalize())
    names = {code: names[0] for code, names in code_names.items() if len(names) == 1}
    labels = (folder / "perch" / "assets" / "label.csv").read_text().splitlines()[1:]
    crosswalk = {code: names[code_species.get(code, code)] for code in labels if code_species.get(code, code) in names}
    (folder / "perch" / "scientific_names.json").write_text(json.dumps({
        "source": TAXONOMY_URL, "license": "Apache-2.0", "names": crosswalk,
    }, indent=2), encoding="utf-8")


class Yamnet:
    name = "yamnet-google-v1"
    embedding_dim = 1024

    def __init__(self):
        self.model = None
        self.labels: list[str] = []
        self.lock = threading.Lock()

    def ready(self) -> bool:
        return (get_settings().model_dir / "yamnet" / "saved_model.pb").exists()

    def load(self):
        if self.model is not None:
            return
        with self.lock:
            if self.model is not None:
                return
            if not self.ready():
                raise RuntimeError("Modelo ausente. Execute: escuta models-download")
            import tensorflow as tf
            tf.config.threading.set_intra_op_parallelism_threads(2)
            tf.config.threading.set_inter_op_parallelism_threads(1)
            folder = get_settings().model_dir / "yamnet"
            self.model = tf.saved_model.load(str(folder))
            label_path = folder / "assets" / "yamnet_class_map.csv"
            with label_path.open(encoding="utf-8") as source:
                self.labels = [row["display_name"] for row in csv.DictReader(source)]

    def predict(self, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        self.load()
        # Short trailing segments are padded explicitly; timestamps keep the actual end.
        audio = np.pad(audio, (0, max(0, SAMPLE_RATE - len(audio)))).astype(np.float32)
        with self.lock:
            scores, embeddings, _ = self.model(audio)
        return np.asarray(scores).mean(axis=0), np.asarray(embeddings).mean(axis=0)


model = Yamnet()


class Perch:
    """Species hypotheses only. An independent validation release is required for confirmation."""
    def __init__(self):
        self.model = None
        self.names: dict[str, str] = {}
        self.labels = []
        self.lock = threading.Lock()

    def ready(self):
        folder = get_settings().model_dir / "perch"
        return (folder / "saved_model.pb").exists() and (folder / "scientific_names.json").exists()

    def predict(self, audio):
        if not self.ready():
            return []
        with self.lock:
            if self.model is None:
                import tensorflow as tf
                folder = get_settings().model_dir / "perch"
                self.model = tf.saved_model.load(str(folder))
                self.labels = (folder / "assets" / "label.csv").read_text().splitlines()[1:]
                self.names = json.loads((folder / "scientific_names.json").read_text())["names"]
            window = resample(audio, 32000)
            window = np.pad(window, (0, max(0, 160000 - len(window))))[:160000]
            peak = np.max(np.abs(window))
            if peak > 0:
                window = window * 0.25 / peak
            outputs = self.model.infer_tf(window[np.newaxis, :])
            logits = np.asarray(outputs["label"])[0]
        ranking = np.argsort(logits)[::-1][:3]
        # Unknown/unmapped labels are omitted, never replaced with a guessed name.
        return [{"scientific_name": self.names[self.labels[i]], "model_label": self.labels[i],
                 "taxonomy_id": f"ebird2021:{self.labels[i]}", "raw_logit": round(float(logits[i]), 5),
                 "model": "perch-v1-version8", "confidence": None,
                 "taxonomy_source": TAXONOMY_URL, "validated": False}
                for i in ranking if self.labels[i] in self.names]


perch = Perch()


def interpret(scores: np.ndarray, labels: list[str]) -> dict:
    ranking = np.argsort(scores)[::-1]
    events = [{"label": labels[i], "raw_score": round(float(scores[i]), 6)} for i in ranking[:5]]
    animals = [(i, GROUPS[labels[i]]) for i in ranking if labels[i] in GROUPS]
    if not animals:
        return {"outcome": "unknown", "group": None, "events": events}
    index, group = animals[0]
    animal_score = float(scores[index])
    speech_score = max((float(scores[i]) for i, label in enumerate(labels) if label == "Speech"), default=0)
    # Operational abstention thresholds; not calibrated posterior probabilities.
    if animal_score < 0.20 or speech_score > max(0.35, animal_score):
        return {"outcome": "unknown", "group": None, "events": events}
    return {"outcome": "partial", "group": group, "events": events,
            "evidence_label": labels[index], "raw_score": round(animal_score, 6)}


def compare_references(embedding: np.ndarray, references: list[dict]) -> list[dict]:
    candidates = []
    norm = np.linalg.norm(embedding)
    for reference in references:
        vector = np.asarray(reference["embedding"], dtype=np.float32)
        denominator = norm * np.linalg.norm(vector)
        similarity = float(np.dot(embedding, vector) / denominator) if denominator else 0
        candidates.append({k: v for k, v in reference.items() if k != "embedding"} | {
            "similarity": round(similarity, 6), "evidence_type": "uncalibrated_reference_similarity",
        })
    return sorted(candidates, key=lambda candidate: candidate["similarity"], reverse=True)[:3]


def analyze(audio: np.ndarray, references: list[dict], stage=lambda value: None, retrieve=None) -> dict:
    started = time.perf_counter()
    stage("Detectando trechos sonoros")
    intervals = segments(audio)
    results = []
    if intervals:
        stage("Carregando modelo acústico")
        model.load()
    for index, (start, end) in enumerate(intervals):
        stage(f"Analisando trecho {index + 1} de {len(intervals)}")
        scores, embedding = model.predict(audio[start:end])
        decision = interpret(scores, model.labels)
        hypotheses = perch.predict(audio[start:end]) if decision["group"] == "Aves" else []
        eligible = retrieve(embedding, decision["group"]) if retrieve and decision["group"] else [r for r in references if r["group"] == decision["group"]]
        candidates = compare_references(embedding, eligible) if decision["group"] else []
        results.append({
            "start": round(start / SAMPLE_RATE, 3), "end": round(end / SAMPLE_RATE, 3),
            **decision, "confidence": None, "candidates": candidates, "species_hypotheses": hypotheses,
        })
    groups = list(dict.fromkeys(r["group"] for r in results if r["group"]))
    return {
        "outcome": "partial" if groups else "unknown", "groups": groups,
        "segments": results, "confidence": None, "model": model.name if intervals else None,
        "model_license": "Apache-2.0" if intervals else None,
        "species_model": "perch-v1-version8" if any(r["species_hypotheses"] for r in results) else None,
        "processing_version": "audio-v1/yamnet-v1", "duration": len(audio) / SAMPLE_RATE,
        "latency_seconds": round(time.perf_counter() - started, 3),
        "notice": (
            "Identificação de grupo, sem confirmação de espécie. Pontuações e semelhanças não são probabilidades."
            if groups else "Não há evidência suficiente para identificar um animal neste áudio."
        ),
    }
