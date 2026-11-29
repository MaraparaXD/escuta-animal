import asyncio
import hashlib
import logging
import secrets
import threading
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import UTC, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from .audio import InvalidAudio, decode, wav_bytes
from .config import get_settings
from .db import (
    Base,
    ClientSession,
    Identification,
    Recording,
    Reference,
    SessionLocal,
    Species,
    engine,
    get_db,
    now,
    uid,
)
from .ml import analyze, model, perch
from .sources import SOURCES
from .storage import Storage

logger = logging.getLogger("escuta")
settings = get_settings()
pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="escuta-inference")
job_slots = threading.BoundedSemaphore(settings.max_pending_jobs)
security = HTTPBearer(auto_error=False)


def delete_recording(db: Session, recording: Recording):
    Storage().delete(recording.object_key)
    for identification in db.scalars(select(Identification).where(Identification.recording_id == recording.id)):
        db.delete(identification)
    db.flush()
    db.delete(recording)
    db.flush()


def purge_expired() -> int:
    with SessionLocal() as db:
        expired = list(db.scalars(select(Recording).where(Recording.created_at < now() - timedelta(days=settings.retention_days))))
        removed = 0
        for recording in expired:
            running = db.scalar(select(Identification).where(Identification.recording_id == recording.id,
                Identification.state.in_(["queued", "processing"])))
            if running:
                continue
            delete_recording(db, recording)
            removed += 1
        db.commit()
    return removed


@asynccontextmanager
async def lifespan(app):
    if settings.production and settings.database_url.startswith("sqlite"):
        raise RuntimeError("Produção requer PostgreSQL e migrações explícitas.")
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(engine)
    with SessionLocal() as db:
        # This MVP has one API process. Interrupted jobs must never stay spinning forever.
        for job in db.scalars(select(Identification).where(Identification.state.in_(["queued", "processing"]))):
            job.state, job.stage, job.error = "failed", "Processamento interrompido", "O servidor reiniciou. Envie novamente."
        db.commit()
    purge_expired()
    async def retention_loop():
        while True:
            await asyncio.sleep(3600)
            try:
                await asyncio.to_thread(purge_expired)
            except Exception:
                logger.exception("Falha na rotina de retenção")
    retention_task = asyncio.create_task(retention_loop())
    yield
    retention_task.cancel()
    try:
        await retention_task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Escuta · Bioacústica", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                   allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"])


class BodyLimit:
    """Limit streamed multipart bodies before Starlette parses/spools them."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit = settings.max_upload_mb * 1024**2 + 65536
        content_length = dict(scope["headers"]).get(b"content-length", b"0")
        try:
            too_large = int(content_length) > limit
        except ValueError:
            too_large = True
        if too_large:
            return await JSONResponse({"detail": "Arquivo excede o limite de tamanho."}, status_code=413)(scope, receive, send)
        total = 0

        async def limited_receive():
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > limit:
                raise HTTPException(413, "Arquivo excede o limite de tamanho.")
            return message
        await self.app(scope, limited_receive, send)


app.add_middleware(BodyLimit)
requests: dict[str, deque] = defaultdict(deque)
request_lock = threading.Lock()


@app.middleware("http")
async def guard(request: Request, call_next):
    if settings.production and request.url.scheme != "https":
        return JSONResponse({"detail": "HTTPS obrigatório."}, status_code=400)
    # IP-based and bounded memory; forwarded headers must come only from trusted proxy.
    key = request.client.host if request.client else "unknown"
    instant = time.monotonic()
    with request_lock:
        if len(requests) > 10000:
            for old in [k for k, v in requests.items() if not v or instant - v[-1] > 60]:
                del requests[old]
        queue = requests[key]
        while queue and instant - queue[0] > 60:
            queue.popleft()
        if len(queue) >= settings.requests_per_minute:
            return JSONResponse({"detail": "Muitas requisições. Aguarde um minuto."}, status_code=429, headers={"Retry-After": "60"})
        queue.append(instant)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


DB = Annotated[Session, Depends(get_db)]


def current_session(db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)]) -> ClientSession:
    if credentials is None:
        raise HTTPException(401, "Sessão necessária.")
    token_hash = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    session = db.scalar(select(ClientSession).where(ClientSession.token_hash == token_hash))
    if session is None:
        raise HTTPException(401, "Sessão inválida.")
    return session


Owner = Annotated[ClientSession, Depends(current_session)]


def owned(db, cls, identifier, owner):
    row = db.get(cls, identifier)
    if row is None or row.session_id != owner.id:
        raise HTTPException(404, "Registro não encontrado.")
    return row


@app.get("/health")
def health(db: DB):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "model_ready": model.ready(), "model": model.name, "species_model_ready": perch.ready(),
            "retention_days": settings.retention_days, "max_duration_seconds": settings.max_duration_seconds,
            "max_upload_mb": settings.max_upload_mb, "validated_species": db.scalar(select(func.count()).select_from(Species).where(Species.validated.is_(True)))}


@app.post("/api/v1/sessions", status_code=201)
def create_session(db: DB):
    token = secrets.token_urlsafe(32)
    row = ClientSession(token_hash=hashlib.sha256(token.encode()).hexdigest())
    db.add(row)
    db.commit()
    return {"token": token, "session_id": row.id}


@app.post("/api/v1/recordings", status_code=201)
def upload_recording(db: DB, owner: Owner, file: Annotated[UploadFile, File()], consent: Annotated[bool, Form()] = False):
    if not consent:
        raise HTTPException(400, "Confirme o envio do áudio para análise no servidor.")
    payload = file.file.read(settings.max_upload_mb * 1024**2 + 1)
    try:
        audio = decode(payload, file.filename or "")
    except InvalidAudio as exc:
        raise HTTPException(422, str(exc)) from exc
    identifier = uid()
    key = f"personal/{owner.id}/{identifier}.wav"
    Storage().put(key, wav_bytes(audio))
    row = Recording(id=identifier, session_id=owner.id, filename=Path(file.filename or "áudio").name[:200],
                    object_key=key, sha256=hashlib.sha256(payload).hexdigest(), duration=len(audio) / 16000)
    db.add(row)
    try:
        db.commit()
    except Exception:
        Storage().delete(key)
        raise
    return {"id": row.id, "duration": row.duration, "created_at": row.created_at}


def reference_payload(db, embedding=None, group=None) -> list[dict]:
    query = select(Reference, Species).join(Species).where(Reference.validation_state == "indexed")
    if group:
        query = query.where(Species.group == group)
    if embedding is not None and engine.dialect.name == "postgresql":
        query = query.order_by(Reference.embedding.cosine_distance(list(embedding))).limit(3)
    rows = db.execute(query).all()
    return [{"reference_id": reference.id, "species_id": species.id,
             "scientific_name": species.scientific_name, "common_name": species.common_name,
             "group": species.group, "author": reference.author, "license": reference.license,
             "license_url": reference.license_url, "original_url": reference.original_url,
             "embedding": reference.embedding} for reference, species in rows if reference.embedding is not None]


def run_job(identifier):
    try:
        with SessionLocal() as db:
            job = db.get(Identification, identifier)
            if job is None:
                return
            job.state, job.stage = "processing", "Preparando áudio"
            db.commit()
            recording = db.get(Recording, job.recording_id)
            audio = decode(Storage().get(recording.object_key), "recording.wav")
            references = reference_payload(db) if engine.dialect.name != "postgresql" else []

        def update_stage(value):
            with SessionLocal() as stage_db:
                current = stage_db.get(Identification, identifier)
                if current:
                    current.stage = value
                    stage_db.commit()

        def retrieve(embedding, group):
            with SessionLocal() as reference_db:
                return reference_payload(reference_db, embedding, group)
        result = analyze(audio, references, update_stage, retrieve if engine.dialect.name == "postgresql" else None)
        with SessionLocal() as db:
            job = db.get(Identification, identifier)
            if job:
                job.result, job.state, job.stage = result, "completed", "Análise concluída"
                db.commit()
    except Exception:
        logger.exception("Falha na identificação %s", identifier)
        with SessionLocal() as db:
            job = db.get(Identification, identifier)
            if job:
                job.state, job.stage = "failed", "Não foi possível analisar"
                job.error = "Falha no processamento. Verifique se o modelo está instalado e tente novamente."
                db.commit()
    finally:
        job_slots.release()


class IdentificationCreate(BaseModel):
    recording_id: str


def serialize_job(db, row):
    recording = db.get(Recording, row.recording_id)
    return {"id": row.id, "recording_id": row.recording_id, "filename": recording.filename,
            "duration": recording.duration, "state": row.state, "stage": row.stage,
            "result": row.result, "error": row.error, "created_at": row.created_at.replace(tzinfo=UTC) if row.created_at.tzinfo is None else row.created_at}


@app.post("/api/v1/identifications", status_code=202)
def identify(body: IdentificationCreate, db: DB, owner: Owner):
    recording = owned(db, Recording, body.recording_id, owner)
    existing = db.scalar(select(Identification).where(Identification.recording_id == recording.id))
    if existing:
        return serialize_job(db, existing)
    if not model.ready():
        raise HTTPException(503, "Modelo indisponível. O administrador precisa executar escuta models-download.")
    if not job_slots.acquire(blocking=False):
        raise HTTPException(503, "A fila está cheia. Tente novamente em instantes.")
    try:
        job = Identification(recording_id=recording.id, session_id=owner.id)
        db.add(job)
        db.commit()
        pool.submit(run_job, job.id)
    except Exception:
        job_slots.release()
        raise
    return serialize_job(db, job)


@app.get("/api/v1/identifications")
def history(db: DB, owner: Owner, limit: int = 30, offset: int = 0):
    rows = db.scalars(select(Identification).where(Identification.session_id == owner.id)
                      .order_by(Identification.created_at.desc()).limit(min(max(limit, 1), 100)).offset(max(offset, 0)))
    return [serialize_job(db, row) for row in rows]


@app.get("/api/v1/identifications/{identifier}")
def get_identification(identifier: str, db: DB, owner: Owner):
    return serialize_job(db, owned(db, Identification, identifier, owner))


@app.get("/api/v1/recordings/{identifier}/audio")
def recording_audio(identifier: str, db: DB, owner: Owner):
    recording = owned(db, Recording, identifier, owner)
    return Response(Storage().get(recording.object_key), media_type="audio/wav")


@app.delete("/api/v1/recordings/{identifier}", status_code=204)
def remove_recording(identifier: str, db: DB, owner: Owner):
    recording = owned(db, Recording, identifier, owner)
    job = db.scalar(select(Identification).where(Identification.recording_id == identifier))
    if job and job.state in {"queued", "processing"}:
        raise HTTPException(409, "Aguarde o fim da análise para excluir este áudio.")
    delete_recording(db, recording)
    db.commit()


@app.delete("/api/v1/identifications/{identifier}", status_code=204)
def remove_identification(identifier: str, db: DB, owner: Owner):
    job = owned(db, Identification, identifier, owner)
    if job.state in {"queued", "processing"}:
        raise HTTPException(409, "Aguarde o fim da análise para excluir este áudio.")
    delete_recording(db, db.get(Recording, job.recording_id))
    db.commit()


@app.delete("/api/v1/session", status_code=204)
def remove_session(db: DB, owner: Owner):
    running = db.scalar(select(Identification).where(Identification.session_id == owner.id,
                        Identification.state.in_(["queued", "processing"])))
    if running:
        raise HTTPException(409, "Aguarde as análises em andamento antes de apagar os dados.")
    for recording in db.scalars(select(Recording).where(Recording.session_id == owner.id)):
        delete_recording(db, recording)
    db.delete(owner)
    db.commit()


def species_payload(db, species):
    references = list(db.scalars(select(Reference).where(Reference.species_id == species.id)))
    return {"id": species.id, "scientific_name": species.scientific_name, "common_name": species.common_name,
            "group": species.group, "region": species.region, "habitat": species.habitat,
            "taxonomy_url": species.taxonomy_url, "validated": species.validated,
            "reference_count": sum(r.object_key is not None for r in references),
            "references": [{"id": r.id, "author": r.author, "source": r.source,
                "license": r.license, "license_url": r.license_url, "original_url": r.original_url,
                "audio_available": r.object_key is not None, "indexed": r.validation_state == "indexed"} for r in references]}


@app.get("/api/v1/species")
def species_list(db: DB, q: str = "", group: str = "", region: str = "", has_audio: bool = False, limit: int = 50, offset: int = 0):
    query = select(Species)
    if q:
        query = query.where(Species.scientific_name.ilike(f"%{q[:100]}%") | Species.common_name.ilike(f"%{q[:100]}%"))
    if group:
        query = query.where(Species.group == group)
    if region:
        query = query.where(Species.region.ilike(f"%{region[:100]}%"))
    if has_audio:
        query = query.where(Species.id.in_(select(Reference.species_id).where(Reference.object_key.is_not(None))))
    return [species_payload(db, s) for s in db.scalars(query.order_by(Species.scientific_name).limit(min(max(limit, 1), 100)).offset(max(offset, 0)))]


@app.get("/api/v1/species/{identifier}")
def get_species(identifier: str, db: DB):
    species = db.get(Species, identifier)
    if species is None:
        raise HTTPException(404, "Espécie não encontrada.")
    return species_payload(db, species)


@app.get("/api/v1/references/{identifier}/audio")
def reference_audio(identifier: str, db: DB):
    reference = db.get(Reference, identifier)
    if reference is None or reference.object_key is None:
        raise HTTPException(404, "Áudio não disponível.")
    return Response(Storage().get(reference.object_key), media_type="audio/wav")


@app.get("/api/v1/sources")
def sources():
    return SOURCES
