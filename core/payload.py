"""Versioned binary envelope embedded into PNG pixels."""

from __future__ import annotations

from dataclasses import dataclass
from struct import Struct

MAGIC = b"SCTK"
VERSION = 1
SALT_SIZE = 16
NONCE_SIZE = 12
TAG_SIZE = 16
HEADER = Struct(">4sBI16s12s")  # magic, version, ciphertext length, salt, nonce
HEADER_SIZE = HEADER.size
OVERHEAD_SIZE = HEADER_SIZE + TAG_SIZE


@dataclass(frozen=True)
class EnvelopeHeader:
    ciphertext_length: int
    salt: bytes
    nonce: bytes
    raw: bytes


def make_header(ciphertext_length: int, salt: bytes, nonce: bytes) -> bytes:
    if not TAG_SIZE <= ciphertext_length <= 0xFFFFFFFF:
        raise ValueError("Panjang pesan terenkripsi tidak valid.")
    if len(salt) != SALT_SIZE or len(nonce) != NONCE_SIZE:
        raise ValueError("Ukuran salt atau nonce tidak valid.")
    return HEADER.pack(MAGIC, VERSION, ciphertext_length, salt, nonce)


def read_header(data: bytes) -> EnvelopeHeader:
    if len(data) < HEADER_SIZE:
        raise ValueError("Gambar tidak memuat header SisipCitra yang lengkap.")
    raw = data[:HEADER_SIZE]
    magic, version, ciphertext_length, salt, nonce = HEADER.unpack(raw)
    if magic != MAGIC:
        raise ValueError("Gambar ini tidak memuat pesan SisipCitra.")
    if version != VERSION:
        raise ValueError(f"Versi payload {version} belum didukung.")
    if ciphertext_length < TAG_SIZE:
        raise ValueError("Panjang payload pada gambar tidak valid.")
    return EnvelopeHeader(ciphertext_length, salt, nonce, raw)


def maximum_message_bytes(capacity_bytes: int) -> int:
    return max(0, capacity_bytes - OVERHEAD_SIZE)
