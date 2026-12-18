import io
from pathlib import Path

import pytest

from app.media import MediaTooLarge, UnsupportedMedia, sniff_format, store_upload


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        (b"RIFF\x24\x00\x00\x00WAVEfmt ", "wav"),
        (b"OggS\x00\x02", "ogg"),
        (b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81", "webm"),
        (b"\x00\x00\x00\x20ftypM4A ", "m4a"),
        (b"ID3\x04\x00\x00", "mp3"),
        (b"\xff\xfb\x90\x64", "mp3"),
        (b"<html><body>", None),
        (b"%PDF-1.7", None),
        (b"", None),
    ],
)
def test_sniff_format(head: bytes, expected: str | None) -> None:
    assert sniff_format(head) == expected


def test_store_upload_hashes_and_keeps_bytes(tmp_path: Path) -> None:
    data = b"RIFF\x00\x00\x00\x00WAVE" + b"x" * 3_000_000
    stored = store_upload(io.BytesIO(data), tmp_path, max_bytes=10_000_000)
    import hashlib

    assert stored.path.read_bytes() == data
    assert stored.sha256 == hashlib.sha256(data).hexdigest()
    assert stored.size_bytes == len(data) and stored.media_format == "wav"


def test_too_large_upload_leaves_no_file(tmp_path: Path) -> None:
    data = b"OggS" + b"x" * 5_000_000
    with pytest.raises(MediaTooLarge):
        store_upload(io.BytesIO(data), tmp_path, max_bytes=1_000_000)
    assert list(tmp_path.iterdir()) == []


def test_unknown_content_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(UnsupportedMedia):
        store_upload(io.BytesIO(b"just text, renamed to .wav"), tmp_path, max_bytes=1000)
