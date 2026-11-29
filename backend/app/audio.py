import io
import math
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from .config import get_settings

SAMPLE_RATE = 16000
EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".m4a", ".mp4", ".aac", ".webm"}


class InvalidAudio(ValueError):
    pass


def magic_valid(data: bytes) -> bool:
    return (
        (data.startswith(b"RIFF") and data[8:12] == b"WAVE")
        or data.startswith((b"fLaC", b"OggS", b"ID3", b"\x1aE\xdf\xa3"))
        or (len(data) > 12 and data[4:8] == b"ftyp")
        or (len(data) > 2 and data[0] == 255 and data[1] & 224 == 224)
    )


def decode(data: bytes, filename: str) -> np.ndarray:
    settings = get_settings()
    suffix = Path(filename).suffix.lower()
    if suffix not in EXTENSIONS or not magic_valid(data):
        raise InvalidAudio("Formato inválido. Envie WAV, FLAC, OGG, MP3, M4A, AAC ou WebM.")
    if len(data) > settings.max_upload_mb * 1024**2:
        raise InvalidAudio("Arquivo excede o limite de tamanho.")
    # Decode in an isolated subprocess. Only file/pipe protocols; no playlists, URLs or shell.
    with tempfile.TemporaryDirectory(prefix="escuta-") as tmp:
        source = Path(tmp) / f"input{suffix}"
        output = Path(tmp) / "output.f32"
        source.write_bytes(data)
        try:
            subprocess.run([
                imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error",
                "-protocol_whitelist", "file,pipe", "-threads", "1", "-i", str(source),
                "-map", "0:a:0", "-vn", "-t", str(settings.max_duration_seconds + 1),
                "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "-y", str(output),
            ], check=True, capture_output=True, timeout=20)
            audio = np.frombuffer(output.read_bytes(), dtype="<f4").copy()
        except (subprocess.SubprocessError, OSError) as exc:
            raise InvalidAudio("Não foi possível decodificar o áudio com segurança.") from exc
    duration = len(audio) / SAMPLE_RATE
    if not 0.5 <= duration <= settings.max_duration_seconds:
        raise InvalidAudio(f"O áudio precisa ter entre 0,5 e {settings.max_duration_seconds} segundos.")
    if not np.isfinite(audio).all():
        raise InvalidAudio("Áudio contém amostras inválidas.")
    return np.clip(audio, -1, 1)


def wav_bytes(audio: np.ndarray) -> bytes:
    stream = io.BytesIO()
    sf.write(stream, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
    return stream.getvalue()


def resample(audio: np.ndarray, rate: int) -> np.ndarray:
    factor = math.gcd(rate, SAMPLE_RATE)
    return resample_poly(audio, rate // factor, SAMPLE_RATE // factor).astype(np.float32)


def segments(audio: np.ndarray) -> list[tuple[int, int]]:
    """Energy gate, then bounded five-second windows. No source separation claims."""
    hop = SAMPLE_RATE // 2
    active = []
    for start in range(0, len(audio), hop):
        part = audio[start:start + hop]
        rms = np.sqrt(np.mean(part**2)) if len(part) else 0
        if rms > 0.003:
            active.append((max(0, start - hop), min(len(audio), start + 2 * hop)))
    merged: list[tuple[int, int]] = []
    for start, end in active:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return [
        (start, min(start + 5 * SAMPLE_RATE, end))
        for first, end in merged for start in range(first, end, 5 * SAMPLE_RATE)
        if end - start >= SAMPLE_RATE // 2
    ]
