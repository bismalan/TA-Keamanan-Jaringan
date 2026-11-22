from __future__ import annotations

import base64
import re
import unittest

from fastapi.testclient import TestClient
from PIL import Image

from app import app
from core.crypto import decrypt_message, encrypt_message
from core.steganography import embed_payload, extract_payload, load_png, to_png_bytes


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        image = Image.new("RGB", (96, 96), color=(63, 97, 152))
        self.cover = to_png_bytes(image)

    def test_pages_and_css_load(self):
        for path in ("/", "/?mode=decode", "/?mode=evaluate", "/assets/vercel.css"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_encode_returns_downloadable_png_with_recoverable_message(self):
        response = self.client.post(
            "/encode",
            data={"message": "Pesan rahasia 🔐", "passphrase": "frasa kuat"},
            files={"image": ("cover.png", self.cover, "image/png")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        match = re.search(r'href="data:image/png;base64,([A-Za-z0-9+/=]+)" download="sisipcitra-hasil.png"', response.text)
        self.assertIsNotNone(match)
        png = base64.b64decode(match.group(1))
        self.assertEqual(decrypt_message(extract_payload(load_png(png)), "frasa kuat"), "Pesan rahasia 🔐")

    def test_decode_and_wrong_password(self):
        stego = embed_payload(load_png(self.cover), encrypt_message("Isi pesan", "kunci"))
        png = to_png_bytes(stego)
        response = self.client.post(
            "/decode", data={"passphrase": "kunci"},
            files={"image": ("stego.png", png, "image/png")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Isi pesan", response.text)
        wrong = self.client.post(
            "/decode", data={"passphrase": "salah"},
            files={"image": ("stego.png", png, "image/png")},
        )
        self.assertEqual(wrong.status_code, 400)
        self.assertIn("Frasa sandi salah", wrong.text)

    def test_evaluate_returns_ten_rows_and_csv(self):
        response = self.client.post(
            "/evaluate", data={"maximum_percent": "50"},
            files={"image": ("cover.png", self.cover, "image/png")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("10/10", response.text)
        self.assertIn('download="sisipcitra-evaluasi.csv"', response.text)
        self.assertEqual(response.text.count("<tr>"), 11)  # Header and ten trials.


if __name__ == "__main__":
    unittest.main()
