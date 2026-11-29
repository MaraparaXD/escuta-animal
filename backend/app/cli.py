import json
from pathlib import Path

import typer
from sqlalchemy import func, select, text

from .db import Base, Reference, SessionLocal, Species, engine
from .ml import download_model
from .sources import CONNECTORS, Metadata, download_reference, import_metadata, index_reference

cli = typer.Typer(help="Curadoria rastreável, modelos e manutenção do Escuta.")


@cli.command()
def init_db():
    """Apenas desenvolvimento. Produção: alembic upgrade head."""
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    typer.echo("Banco inicializado.")


@cli.command()
def init_storage():
    from .storage import Storage
    storage = Storage()
    if storage.client:
        from botocore.exceptions import ClientError
        for name in [storage.settings.s3_bucket, "escuta-models", "escuta-artifacts"]:
            try:
                storage.client.head_bucket(Bucket=name)
            except ClientError:
                storage.client.create_bucket(Bucket=name)
    typer.echo("Armazenamento inicializado; buckets permanecem privados.")


@cli.command()
def bootstrap_demo():
    """Baixa exatamente uma referência CC0 com revisão e hash registrados."""
    rows = json.loads((Path(__file__).parent / "data" / "curated.json").read_text(encoding="utf-8"))
    with SessionLocal() as db:
        for row in rows:
            reference = import_metadata(db, Metadata.model_validate(row), reviewed=True)
            species = db.get(Species, reference.species_id)
            species.common_name = row.get("common_name")
            species.region = row.get("region")
            reference.provenance = row["provenance"]
            reference.recorded_at = row.get("recorded_at")
            db.commit()
            if not reference.object_key:
                download_reference(db, reference)
            if reference.validation_state != "indexed":
                index_reference(db, reference)
            typer.echo(f"Referência CC0 pronta: {reference.id}")


@cli.command()
def models_download(name: str = "all"):
    from .config import get_settings
    from .storage import Storage
    storage = Storage()
    for item in (["yamnet", "perch"] if name == "all" else [name]):
        typer.echo(json.dumps(download_model(item), indent=2))
        if storage.client:
            for path in (get_settings().model_dir / item).rglob("*"):
                if path.is_file():
                    storage.client.upload_file(str(path), "escuta-models", f"{item}/{path.relative_to(get_settings().model_dir / item).as_posix()}")


@cli.command()
def query(source: str, name: str, output: Path = Path("data/query.json"), limit: int = 5):
    """Uma página de metadados, sem baixar gravações."""
    if source not in CONNECTORS:
        raise typer.BadParameter("Fonte não suportada")
    connector = CONNECTORS[source]()
    try:
        rows = connector.query(name, limit)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps([row.model_dump() for row in rows], ensure_ascii=False, indent=2), encoding="utf-8")
        typer.echo(f"{len(rows)} candidatos salvos em {output}. Revise táxon, licença e autoria antes de importar.")
    finally:
        connector.close()


@cli.command()
def import_file(path: Path, reviewed: bool = False):
    """Importa JSON revisado; rejeita NC/ND/SA ou licença inconsistente."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    with SessionLocal() as db:
        for row in rows:
            try:
                ref = import_metadata(db, Metadata.model_validate(row), reviewed)
                typer.echo(f"Importado: {ref.id} ({ref.source}:{ref.source_id})")
            except ValueError as exc:
                db.rollback()
                typer.echo(f"Rejeitado: {row.get('source_id')} — {exc}")


@cli.command()
def download(reference_id: str):
    with SessionLocal() as db:
        reference = db.get(Reference, reference_id)
        if not reference:
            raise typer.BadParameter("Referência não encontrada")
        download_reference(db, reference)
        typer.echo(f"Baixado e validado: {reference.id}; SHA256={reference.sha256}")


@cli.command()
def index(reference_id: str):
    """Processa, extrai embeddings reais e indexa a referência."""
    with SessionLocal() as db:
        reference = db.get(Reference, reference_id)
        if not reference:
            raise typer.BadParameter("Referência não encontrada")
        index_reference(db, reference)
        typer.echo(f"Indexado: {reference.id}; dimensão={len(reference.embedding)}")


@cli.command()
def validate(path: Path):
    from .audio import decode
    audio = decode(path.read_bytes(), path.name)
    typer.echo(f"Válido: {len(audio) / 16000:.3f}s, mono, 16000 Hz")


@cli.command()
def coverage(output: Path | None = None):
    from .config import get_settings
    output = output or get_settings().artifacts_dir / "coverage.json"
    with SessionLocal() as db:
        rows = []
        for species in db.scalars(select(Species)):
            total = db.scalar(select(func.count()).select_from(Reference).where(Reference.species_id == species.id))
            indexed = db.scalar(select(func.count()).select_from(Reference).where(Reference.species_id == species.id, Reference.validation_state == "indexed"))
            rows.append({"species_id": species.id, "scientific_name": species.scientific_name,
                         "group": species.group, "references": total, "indexed": indexed,
                         "species_recognition_validated": species.validated})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    from .storage import Storage
    storage = Storage()
    if storage.client:
        storage.client.upload_file(str(output), "escuta-artifacts", "coverage.json")
    typer.echo(str(output))


@cli.command()
def purge():
    from .main import purge_expired
    typer.echo(f"{purge_expired()} gravações vencidas excluídas.")


@cli.command()
def evaluate(manifest: Path, output: Path | None = None):
    from .config import get_settings
    from .evaluation import evaluate as run
    output = output or get_settings().artifacts_dir / "evaluation.json"
    result = run(manifest, output)
    typer.echo(f"{result['n_test_recordings']} gravações avaliadas. Relatório: {output}")


if __name__ == "__main__":
    cli()
