"""Password-based AES-GCM encryption for text payloads."""

from __future__ import annotations

import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from core.payload import (
    HEADER_SIZE,
    NONCE_SIZE,
    SALT_SIZE,
    TAG_SIZE,
    make_header,
    read_header,
)

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
KEY_LENGTH = 32


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    if not passphrase:
        raise ValueError("Frasa sandi tidak boleh kosong.")
    kdf = Scrypt(salt=salt, length=KEY_LENGTH, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)
    return kdf.derive(passphrase.encode("utf-8"))


def encrypt_message(message: str, passphrase: str) -> bytes:
    if not message:
        raise ValueError("Pesan tidak boleh kosong.")
    plaintext = message.encode("utf-8")
    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    header = make_header(len(plaintext) + TAG_SIZE, salt, nonce)
    key = _derive_key(passphrase, salt)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, header)
    return header + ciphertext


def decrypt_message(payload: bytes, passphrase: str) -> str:
    header = read_header(payload)
    expected = HEADER_SIZE + header.ciphertext_length
    if len(payload) != expected:
        raise ValueError("Panjang data tersembunyi tidak sesuai dengan header.")
    key = _derive_key(passphrase, header.salt)
    try:
        plaintext = AESGCM(key).decrypt(header.nonce, payload[HEADER_SIZE:], header.raw)
    except InvalidTag as exc:
        raise ValueError("Frasa sandi salah atau gambar telah berubah.") from exc
    try:
        return plaintext.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Pesan hasil dekripsi bukan teks UTF-8 yang valid.") from exc
