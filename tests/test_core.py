from __future__ import annotations

import unittest
from io import BytesIO

import numpy as np
from PIL import Image

from core.crypto import decrypt_message, encrypt_message
from core.evaluation import evaluate
from core.payload import HEADER_SIZE
from core.steganography import (
    capacity_bytes,
    embed_payload,
    extract_payload,
    load_png,
    to_png_bytes,
)


class SisipCitraTests(unittest.TestCase):
    def setUp(self):
        self.cover = Image.new("RGB", (96, 96), color=(42, 130, 205))

    def test_png_round_trip_unicode_message(self):
        message = "Praktikum dimulai pukul 09.00 🔐"
        encrypted = encrypt_message(message, "frasa sandi yang kuat")
        result = embed_payload(self.cover, encrypted)
        reopened = load_png(to_png_bytes(result))
        self.assertEqual(decrypt_message(extract_payload(reopened), "frasa sandi yang kuat"), message)

    def test_wrong_password_is_rejected(self):
        result = embed_payload(self.cover, encrypt_message("rahasia", "benar"))
        with self.assertRaisesRegex(ValueError, "salah atau gambar"):
            decrypt_message(extract_payload(result), "keliru")

    def test_tampered_ciphertext_is_rejected(self):
        result = embed_payload(self.cover, encrypt_message("rahasia", "benar"))
        pixels = np.asarray(result).copy()
        index = HEADER_SIZE * 8 // 3 + 2
        pixels[index // result.width, index % result.width, 0] ^= 1
        tampered = Image.fromarray(pixels)
        with self.assertRaisesRegex(ValueError, "salah atau gambar"):
            decrypt_message(extract_payload(tampered), "benar")

    def test_alpha_channel_is_unchanged(self):
        cover = Image.new("RGBA", (96, 96), color=(42, 130, 205, 77))
        result = embed_payload(cover, encrypt_message("isi", "kunci"))
        self.assertEqual(result.mode, "RGBA")
        np.testing.assert_array_equal(np.asarray(cover)[:, :, 3], np.asarray(result)[:, :, 3])

    def test_common_png_color_modes_are_accepted(self):
        palette = Image.new("P", (96, 96), color=1)
        palette.putpalette([0, 0, 0, 42, 130, 205] + [0] * (256 * 3 - 6))
        grayscale = Image.new("L", (96, 96), color=120)
        black_white = Image.new("1", (96, 96), color=1)
        gray_alpha = Image.new("LA", (96, 96), color=(120, 77))
        for original in (palette, grayscale, black_white, gray_alpha):
            with self.subTest(mode=original.mode):
                raw = BytesIO()
                original.save(raw, format="PNG")
                normalized = load_png(raw.getvalue())
                self.assertIn(normalized.mode, ("RGB", "RGBA"))
                result = embed_payload(normalized, encrypt_message("pesan", "kunci"))
                reopened = load_png(to_png_bytes(result))
                self.assertEqual(decrypt_message(extract_payload(reopened), "kunci"), "pesan")

    def test_palette_transparency_is_preserved(self):
        palette = Image.new("P", (96, 96), color=1)
        palette.putpalette([0, 0, 0, 42, 130, 205] + [0] * (256 * 3 - 6))
        palette.putpixel((0, 0), 0)
        palette.info["transparency"] = 0
        raw = BytesIO()
        palette.save(raw, format="PNG")
        normalized = load_png(raw.getvalue())
        self.assertEqual(normalized.mode, "RGBA")
        result = embed_payload(normalized, encrypt_message("pesan", "kunci"))
        np.testing.assert_array_equal(np.asarray(normalized)[:, :, 3], np.asarray(result)[:, :, 3])

    def test_capacity_and_non_stego_image_errors(self):
        self.assertEqual(capacity_bytes(self.cover), 96 * 96 * 3 // 8)
        with self.assertRaisesRegex(ValueError, "kapasitas"):
            embed_payload(self.cover, b"x" * (capacity_bytes(self.cover) + 1))
        with self.assertRaisesRegex(ValueError, "tidak memuat pesan"):
            extract_payload(self.cover)

    def test_evaluation_has_ten_distinct_sizes_and_recovers_all(self):
        rows = evaluate(self.cover, 50)
        self.assertEqual(len(rows), 10)
        self.assertEqual(len({row["Pesan (byte)"] for row in rows}), 10)
        self.assertTrue(all(row["Pesan cocok"] for row in rows))
        self.assertTrue(all(0 <= row["SSIM"] <= 1 for row in rows))


if __name__ == "__main__":
    unittest.main()
