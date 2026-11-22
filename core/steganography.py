"""One-bit LSB embedding in the RGB channels of a PNG image."""

from __future__ import annotations

from io import BytesIO

import numpy as np
from PIL import Image, UnidentifiedImageError

from core.payload import HEADER_SIZE, read_header

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
MAX_PIXELS = 12_000_000


def load_png(data: bytes) -> Image.Image:
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Unggah gambar berformat PNG.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Ukuran file melebihi batas 15 MB.")
    try:
        with Image.open(BytesIO(data)) as source:
            if source.format != "PNG":
                raise ValueError("Unggah gambar berformat PNG.")
            if source.width * source.height > MAX_PIXELS:
                raise ValueError("Resolusi gambar terlalu besar (maksimum 12 juta piksel).")
            source.load()
            if source.mode in ("RGB", "RGBA"):
                return source.copy()
            if source.mode in ("1", "L", "P"):
                target = "RGBA" if "transparency" in source.info else "RGB"
                return source.convert(target)
            if source.mode == "LA":
                return source.convert("RGBA")
            raise ValueError(
                f"PNG dengan mode warna {source.mode} belum didukung. "
                "Simpan ulang sebagai PNG RGB atau RGBA 8-bit."
            )
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("File PNG tidak dapat dibaca atau rusak.") from exc


def capacity_bytes(image: Image.Image) -> int:
    _validate_mode(image)
    return image.width * image.height * 3 // 8


def _validate_mode(image: Image.Image) -> None:
    if image.mode not in ("RGB", "RGBA"):
        raise ValueError("Gambar harus berformat RGB atau RGBA 8-bit.")


def embed_payload(image: Image.Image, payload: bytes) -> Image.Image:
    _validate_mode(image)
    if not payload:
        raise ValueError("Payload tidak boleh kosong.")
    if len(payload) > capacity_bytes(image):
        raise ValueError("Pesan melebihi kapasitas gambar. Pilih gambar lebih besar atau persingkat pesan.")
    pixels = np.asarray(image).copy()
    rgb = pixels[:, :, :3].copy().reshape(-1)
    bits = np.unpackbits(np.frombuffer(payload, dtype=np.uint8))
    rgb[: len(bits)] = (rgb[: len(bits)] & 0xFE) | bits
    pixels[:, :, :3] = rgb.reshape(image.height, image.width, 3)
    return Image.fromarray(pixels)


def extract_payload(image: Image.Image) -> bytes:
    _validate_mode(image)
    rgb = np.asarray(image)[:, :, :3].reshape(-1)
    if rgb.size < HEADER_SIZE * 8:
        raise ValueError("Gambar terlalu kecil untuk memuat header SisipCitra.")
    first = np.packbits(rgb[: HEADER_SIZE * 8] & 1).tobytes()
    header = read_header(first)
    total_bytes = HEADER_SIZE + header.ciphertext_length
    if total_bytes > capacity_bytes(image):
        raise ValueError("Panjang payload pada gambar melebihi kapasitasnya.")
    return np.packbits(rgb[: total_bytes * 8] & 1).tobytes()


def to_png_bytes(image: Image.Image) -> bytes:
    _validate_mode(image)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
