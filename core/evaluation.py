"""Run ten payload-size trials against the same cover image."""

from __future__ import annotations

from PIL import Image

from core.crypto import decrypt_message, encrypt_message
from core.metrics import compare_images
from core.payload import maximum_message_bytes
from core.steganography import capacity_bytes, embed_payload, extract_payload, load_png, to_png_bytes


def evaluate(image: Image.Image, maximum_percent: int = 50) -> list[dict[str, object]]:
    if not 10 <= maximum_percent <= 90:
        raise ValueError("Batas pemakaian kapasitas harus antara 10% dan 90%.")
    available = maximum_message_bytes(capacity_bytes(image))
    upper = available * maximum_percent // 100
    if upper < 10:
        raise ValueError("Gambar terlalu kecil untuk 10 ukuran payload berbeda.")
    sizes = [upper * i // 10 for i in range(1, 11)]
    if len(set(sizes)) != 10:
        raise ValueError("Gambar terlalu kecil untuk 10 ukuran payload berbeda.")

    results = []
    for index, size in enumerate(sizes, start=1):
        message = "A" * size  # ASCII makes character count equal UTF-8 byte count.
        encrypted = encrypt_message(message, "sisipcitra-evaluasi")
        stego = embed_payload(image, encrypted)
        restored = load_png(to_png_bytes(stego))
        recovered = decrypt_message(extract_payload(restored), "sisipcitra-evaluasi")
        quality = compare_images(image, restored)
        results.append(
            {
                "Percobaan": index,
                "Pesan (byte)": size,
                "Data tertanam (byte)": len(encrypted),
                "Kapasitas terpakai (%)": round(len(encrypted) / capacity_bytes(image) * 100, 2),
                "PSNR (dB)": round(quality["psnr"], 3),
                "SSIM": round(quality["ssim"], 6),
                "Pesan cocok": recovered == message,
            }
        )
    return results
