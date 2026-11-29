"""Read-only, bounded connectors. No public API endpoint performs ingestion."""
import hashlib
import html
import re
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field
from sqlalchemy import select

from .audio import decode, wav_bytes
from .config import get_settings
from .db import Reference, Species
from .ml import model
from .storage import Storage

SOURCES = [
    {"id": "wikimedia", "name": "Wikimedia Commons", "url": "https://commons.wikimedia.org", "status": "enabled", "note": "Apenas arquivos CC0 e CC BY verificados por item."},
    {"id": "inaturalist", "name": "iNaturalist", "url": "https://www.inaturalist.org", "status": "enabled", "note": "Licença do som separada da observação; coordenadas não importadas."},
    {"id": "xeno-canto", "name": "Xeno-canto", "url": "https://xeno-canto.org", "status": "requires_key", "note": "API v3 configurável; licença verificada por gravação."},
    {"id": "freesound", "name": "Freesound", "url": "https://freesound.org", "status": "requires_permission", "note": "Uso comercial da API depende de acordo e chave."},
    {"id": "gbif", "name": "GBIF", "url": "https://www.gbif.org", "status": "taxonomy", "note": "Resolução taxonômica; não transfere direitos de mídia."},
]


def clean(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def approved_license(name: str, url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"creativecommons.org", "www.creativecommons.org"}:
        return False
    path = parsed.path.lower().rstrip("/")
    normalized = re.sub(r"[\s_]", "-", name.strip().lower())
    if normalized in {"cc0", "cc0-1.0", "cc-zero"}:
        return bool(re.fullmatch(r"/publicdomain/zero/1\.0(?:/deed(?:\.[a-z-]+)?)?", path))
    match = re.fullmatch(r"cc-?by-?(1\.0|2\.0|2\.5|3\.0|4\.0)", normalized)
    return bool(match and re.fullmatch(rf"/licenses/by/{re.escape(match[1])}(?:/deed(?:\.[a-z-]+)?)?", path))


class Metadata(BaseModel):
    source: str
    source_id: str
    original_url: str
    audio_url: str
    author: str
    license: str
    license_url: str
    scientific_name: str
    common_name: str | None = None
    group: str = "Aves"
    region: str | None = None
    recorded_at: str | None = None
    quality: str | None = None
    provenance: dict = Field(default_factory=dict)


class Connector:
    def __init__(self, transport=None):
        self.settings = get_settings()
        self.client = httpx.Client(timeout=30, headers={"User-Agent": self.settings.user_agent}, transport=transport)

    def get(self, url, **params):
        # One page per CLI call. Never chase pagination silently or retry 429.
        response = self.client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    def close(self):
        self.client.close()


class Wikimedia(Connector):
    def query(self, scientific_name: str, limit=5) -> list[Metadata]:
        response = self.get("https://commons.wikimedia.org/w/api.php", action="query",
            generator="search", gsrsearch=f'filetype:audio "{scientific_name}"',
            gsrnamespace=6, gsrlimit=min(limit, 20), prop="imageinfo", iiprop="url|extmetadata", format="json")
        records = []
        for page in response.get("query", {}).get("pages", {}).values():
            info = page.get("imageinfo", [{}])[0]
            meta = info.get("extmetadata", {})
            def value(key, metadata=meta):
                return clean(str(metadata.get(key, {}).get("value", "")))
            # Search hits are candidates; exact name in title required, still curator reviewed.
            if scientific_name.lower().replace(" ", "_") not in page["title"].lower().replace(" ", "_"):
                continue
            records.append(Metadata(
                source="wikimedia", source_id=str(page["pageid"]),
                original_url=info.get("descriptionurl", ""), audio_url=info.get("url", "").split("?")[0],
                author=value("Artist"), license=value("LicenseShortName"), license_url=value("LicenseUrl"),
                scientific_name=scientific_name, recorded_at=value("DateTimeOriginal"),
                provenance={"title": page["title"], "description": value("ImageDescription"),
                            "credit": value("Credit"), "retrieval": "MediaWiki imageinfo/extmetadata"},
            ))
        return records


class INaturalist(Connector):
    def query(self, scientific_name: str, limit=5) -> list[Metadata]:
        response = self.get("https://api.inaturalist.org/v1/observations", taxon_name=scientific_name,
            sounds="true", quality_grade="research", per_page=min(limit, 20), geo="false")
        records = []
        license_urls = {"cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
                        "cc-by": "https://creativecommons.org/licenses/by/4.0/"}
        for obs in response.get("results", []):
            taxon = obs.get("taxon", {})
            if taxon.get("name") != scientific_name or taxon.get("rank") != "species":
                continue
            for sound in obs.get("sounds", []):
                license_code = sound.get("license_code") or "unknown"
                # API uses unversioned codes: version needs individual verification; fail closed.
                records.append(Metadata(source="inaturalist", source_id=str(sound["id"]),
                    original_url=obs["uri"], audio_url=sound.get("file_url", ""),
                    author=sound.get("attribution") or obs["user"]["login"],
                    license=license_code if license_code == "cc0" else "unverified-version",
                    license_url=license_urls.get(license_code, ""), scientific_name=scientific_name,
                    common_name=taxon.get("preferred_common_name"), recorded_at=obs.get("observed_on"),
                    provenance={"observation_id": obs["id"], "taxon_id": taxon["id"], "license_code": license_code}))
        return records


class XenoCanto(Connector):
    def query(self, scientific_name: str, limit=5) -> list[Metadata]:
        if not self.settings.xeno_canto_key:
            raise ValueError("Configure XENO_CANTO_KEY obtida no perfil de xeno-canto.org.")
        response = self.get("https://xeno-canto.org/api/3/recordings", query=f'sp:"{scientific_name}"',
                            key=self.settings.xeno_canto_key, page=1)
        records = []
        for row in response.get("recordings", [])[:min(limit, 20)]:
            url = row.get("lic", "")
            parts = urlparse(url).path.strip("/").split("/")
            name = "CC " + " ".join(parts[1:3]).upper() if parts and parts[0] == "licenses" else "unknown"
            actual_name = f'{row.get("gen", "")} {row.get("sp", "")}'
            if actual_name != scientific_name:
                continue
            records.append(Metadata(source="xeno-canto", source_id=str(row["id"]),
                original_url=f'https://xeno-canto.org/{row["id"]}', audio_url="https:" + row["file"] if row["file"].startswith("//") else row["file"],
                author=row.get("rec", ""), license=name, license_url=url, scientific_name=actual_name,
                common_name=row.get("en"), recorded_at=row.get("date"), quality=row.get("q"),
                provenance={"type": row.get("type"), "country": row.get("cnt")}))
        return records


class Freesound(Connector):
    def query(self, scientific_name: str, limit=5) -> list[Metadata]:
        if not self.settings.freesound_key or not self.settings.freesound_commercial_permission:
            raise ValueError("Freesound bloqueado: requer chave e permissão comercial documentada (FREESOUND_COMMERCIAL_PERMISSION).")
        response = self.get("https://freesound.org/apiv2/search/text/", query=scientific_name,
            token=self.settings.freesound_key, page_size=min(limit, 20),
            fields="id,name,url,username,license,previews,description")
        # Tags cannot establish taxonomy. Return candidates; import requires curator scientific name.
        records = []
        for row in response.get("results", []):
            url = row["license"]
            license_name = "CC0" if "/zero/" in url else "CC BY 4.0" if "/by/4.0" in url else "unapproved"
            records.append(Metadata(source="freesound", source_id=str(row["id"]), original_url=row["url"],
                audio_url=row.get("previews", {}).get("preview-hq-mp3", ""), author=row["username"],
                license=license_name, license_url=url, scientific_name=scientific_name,
                provenance={"description": clean(row["description"]), "taxonomy_requires_review": True}))
        return records


class GBIF(Connector):
    def resolve(self, name: str) -> dict:
        result = self.get("https://api.gbif.org/v1/species/match", name=name, strict="true", rank="species")
        if result.get("matchType") not in {"EXACT"} or result.get("confidence", 0) < 95 or result.get("rank") != "SPECIES":
            raise ValueError(f"Táxon ambíguo ou não resolvido: {name}")
        key = result.get("acceptedUsageKey") or result["usageKey"]
        accepted = self.get(f"https://api.gbif.org/v1/species/{key}")
        return {"id": f"gbif:{key}", "scientific_name": accepted["canonicalName"],
                "taxonomy_url": f"https://www.gbif.org/species/{key}"}


CONNECTORS = {"wikimedia": Wikimedia, "inaturalist": INaturalist, "xeno-canto": XenoCanto, "freesound": Freesound}


def import_metadata(db, metadata: Metadata, reviewed=False) -> Reference:
    if not reviewed:
        raise ValueError("A associação entre áudio e táxon precisa de revisão explícita do curador.")
    if not approved_license(metadata.license, metadata.license_url) or not metadata.author:
        raise ValueError("Licença ou atribuição não aprovada: somente CC0 e CC BY verificadas.")
    existing = db.scalar(select(Reference).where(Reference.source == metadata.source, Reference.source_id == metadata.source_id))
    if existing:
        return existing
    resolver = GBIF()
    try:
        taxon = resolver.resolve(metadata.scientific_name)
    finally:
        resolver.close()
    species = db.get(Species, taxon["id"])
    if species is None:
        species = Species(**taxon, common_name=metadata.common_name, group=metadata.group, region=metadata.region)
        db.add(species)
        db.flush()
    reference = Reference(species_id=species.id, **metadata.model_dump(exclude={"scientific_name", "common_name", "group", "region"}))
    db.add(reference)
    db.commit()
    return reference


HOSTS = {
    "wikimedia": {"upload.wikimedia.org"},
    "inaturalist": {"static.inaturalist.org", "inaturalist-open-data.s3.amazonaws.com", "static.inaturalist.org.s3.amazonaws.com"},
    "xeno-canto": {"xeno-canto.org", "www.xeno-canto.org"},
    "freesound": {"cdn.freesound.org", "freesound.org"},
}


def download_reference(db, reference: Reference):
    if not approved_license(reference.license, reference.license_url):
        raise ValueError("Licença não aprovada")
    url = reference.audio_url
    data = bytearray()
    # Validate every redirect; CLI never downloads arbitrary user-provided URLs.
    with httpx.Client(timeout=40, headers={"User-Agent": get_settings().user_agent}) as client:
        for _ in range(4):
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname not in HOSTS.get(reference.source, set()):
                raise ValueError("Host de mídia não autorizado")
            with client.stream("GET", url) as response:
                if response.is_redirect:
                    url = str(response.url.join(response.headers["location"]))
                    continue
                response.raise_for_status()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > get_settings().max_upload_mb * 1024**2:
                        raise ValueError("Referência excede tamanho permitido")
                break
        else:
            raise ValueError("Redirecionamentos em excesso")
    digest = hashlib.sha256(data).hexdigest()
    expected = reference.provenance.get("expected_sha256")
    if expected and expected != digest:
        raise ValueError("O áudio da fonte mudou em relação ao arquivo revisado.")
    duplicate = db.scalar(select(Reference).where(Reference.sha256 == digest, Reference.id != reference.id))
    if duplicate:
        raise ValueError(f"Conteúdo duplicado da referência {duplicate.id}")
    audio = decode(bytes(data), urlparse(url).path)
    reference.object_key = f"references/{reference.id}.wav"
    Storage().put(reference.object_key, wav_bytes(audio))
    reference.sha256 = digest
    reference.duration = len(audio) / 16000
    reference.format = "wav/pcm16/mono/16000"
    reference.validation_state = "validated_file"
    db.commit()


def index_reference(db, reference: Reference):
    if not reference.object_key:
        raise ValueError("Baixe e valide a referência primeiro")
    audio = decode(Storage().get(reference.object_key), "reference.wav")
    vectors = [model.predict(audio[start:start + 80000])[1] for start in range(0, len(audio), 80000)]
    import numpy as np
    reference.embedding = np.mean(vectors, axis=0).tolist()
    reference.processing_version = "yamnet-google-v1/mean-v1"
    reference.validation_state = "indexed"
    db.commit()
