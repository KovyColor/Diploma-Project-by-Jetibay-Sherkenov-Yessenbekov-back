"""API-05: media verification and storage.

Format is decided by magic bytes, never by the file extension or the
client's Content-Type. The file is copied in chunks while SHA-256 is
computed, so it is never held in memory as a whole.
"""

import hashlib
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

CHUNK = 1024 * 1024


class UnsupportedMedia(Exception):
    """The content is not one of the accepted audio containers."""


class MediaTooLarge(Exception):
    """The upload is bigger than the configured limit."""


def sniff_format(head: bytes) -> str | None:
    """Return the container name for the first bytes of a file, or None."""
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "wav"
    if head[:4] == b"OggS":
        return "ogg"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        # Matroska/WebM: what browsers produce with MediaRecorder (FR-02).
        return "webm"
    if len(head) >= 8 and head[4:8] == b"ftyp":
        return "m4a"
    if head[:3] == b"ID3" or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
        return "mp3"
    return None


@dataclass(frozen=True)
class StoredMedia:
    path: Path
    relative_path: str
    media_format: str
    size_bytes: int
    sha256: str


def store_upload(src: BinaryIO, media_dir: Path, max_bytes: int) -> StoredMedia:
    head = src.read(64)
    media_format = sniff_format(head)
    if media_format is None:
        raise UnsupportedMedia()

    media_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4()}.{media_format}"
    final = media_dir / name
    tmp = media_dir / f".{name}.part"
    digest = hashlib.sha256()
    size = 0
    try:
        with open(tmp, "wb") as out:
            chunk = head
            while chunk:
                size += len(chunk)
                if size > max_bytes:
                    raise MediaTooLarge()
                digest.update(chunk)
                out.write(chunk)
                chunk = src.read(CHUNK)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, final)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return StoredMedia(final, name, media_format, size, digest.hexdigest())
