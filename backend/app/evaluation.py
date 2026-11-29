"""Offline evaluation with origin-group isolation; never a calibration claim."""
import hashlib
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

from .audio import decode
from .ml import analyze


def validate_manifest(rows: list[dict], root: Path):
    groups: dict[str, str] = {}
    hashes: dict[str, str] = {}
    for row in rows:
        split = row["split"]
        if split not in {"reference", "train", "calibration", "test"}:
            raise ValueError("Split inválido")
        group = row["origin_group"]
        if not group:
            raise ValueError("Identificador da gravação original obrigatório")
        if group in groups and groups[group] != split:
            raise ValueError(f"Vazamento da gravação original: {group}")
        groups[group] = split
        path = root / row["audio_path"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in hashes and hashes[digest] != split:
            raise ValueError("Mesmo conteúdo em splits distintos")
        hashes[digest] = split
    if not any(row["split"] == "test" for row in rows):
        raise ValueError("Manifesto precisa conter um conjunto test independente")


def evaluate(manifest_path: Path, output: Path):
    rows = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent
    validate_manifest(rows, root)
    predictions = []
    for row in rows:
        if row["split"] != "test":
            continue
        source = root / row["audio_path"]
        started = time.perf_counter()
        result = analyze(decode(source.read_bytes(), source.name), [])
        # Multi-label audio must provide expected_groups; evaluate presence per group separately.
        hypotheses = {}
        for segment in result["segments"]:
            for candidate in segment["species_hypotheses"]:
                name = candidate["scientific_name"]
                hypotheses[name] = max(hypotheses.get(name, -np.inf), candidate["raw_logit"])
        ranking = sorted(hypotheses, key=hypotheses.get, reverse=True)
        predictions.append({"origin_group": row["origin_group"], "expected_groups": row["expected_groups"],
            "predicted_groups": result["groups"], "expected_species": row.get("expected_species"),
            "species_top3": ranking[:3], "latency_seconds": time.perf_counter() - started,
            "duration": result["duration"], "condition": row.get("condition", "unspecified")})
    labels = sorted({group for r in predictions for group in r["expected_groups"] + r["predicted_groups"]})
    reports = {}
    for group in labels:
        truth = [group in r["expected_groups"] for r in predictions]
        predicted = [group in r["predicted_groups"] for r in predictions]
        reports[group] = {"classification": classification_report(truth, predicted, labels=[False, True], zero_division=0, output_dict=True),
                          "confusion_matrix_absent_present": confusion_matrix(truth, predicted, labels=[False, True]).tolist()}
    species_rows = [r for r in predictions if r["expected_species"]]
    unknown = [r for r in predictions if not r["expected_groups"]]
    conditions = defaultdict(list)
    for row in predictions:
        conditions[row["condition"]].append(row["latency_seconds"])
    result = {"n_test_recordings": len(predictions), "group_metrics": reports,
        "species_top1": sum(bool(r["species_top3"]) and r["species_top3"][0] == r["expected_species"] for r in species_rows) / len(species_rows) if species_rows else None,
        "species_top3": sum(r["expected_species"] in r["species_top3"] for r in species_rows) / len(species_rows) if species_rows else None,
        "unknown_rejection_rate": sum(not r["predicted_groups"] for r in unknown) / len(unknown) if unknown else None,
        "latency_p50_seconds": float(np.median([r["latency_seconds"] for r in predictions])),
        "latency_p95_seconds": float(np.percentile([r["latency_seconds"] for r in predictions], 95)),
        "conditions": {k: {"n": len(v), "mean_latency_seconds": float(np.mean(v))} for k, v in conditions.items()},
        "calibration": None, "notice": "Nenhuma probabilidade calibrada produzida. Top-k de espécies mede hipóteses, não confirmações.",
        "predictions": predictions}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
