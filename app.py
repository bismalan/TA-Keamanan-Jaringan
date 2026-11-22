"""Vercel-compatible FastAPI interface for SisipCitra."""

from __future__ import annotations

import base64
import csv
from io import BytesIO, StringIO
import math
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image

from core.crypto import decrypt_message, encrypt_message
from core.evaluation import evaluate
from core.metrics import compare_images
from core.payload import maximum_message_bytes
from core.steganography import capacity_bytes, embed_payload, extract_payload, load_png, to_png_bytes

BASE = Path(__file__).resolve().parent
MAX_UPLOAD_BYTES = 3 * 1024 * 1024  # Keep multipart requests below Vercel's default body limit.
MAX_RESULT_BYTES = 2_500_000  # Base64 result plus page stays below the response limit.

app = FastAPI(title="SisipCitra", docs_url=None, redoc_url=None)
app.mount("/assets", StaticFiles(directory=BASE / "assets"), name="assets")
templates = Jinja2Templates(directory=BASE / "templates")


@app.middleware("http")
async def prevent_sensitive_page_caching(request: Request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith("/assets/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def render_page(request: Request, mode: str = "encode", *, error: str | None = None,
                result: dict | None = None, status_code: int = 200):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"mode": mode, "error": error, "result": result},
        status_code=status_code,
    )


async def read_image(upload: UploadFile) -> Image.Image:
    raw = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("Untuk versi Vercel, ukuran gambar maksimal 3 MB.")
    return load_png(raw)


def preview_data(image: Image.Image) -> str:
    preview = image.copy()
    preview.thumbnail((560, 360))
    output = BytesIO()
    preview.save(output, format="PNG")
    return base64.b64encode(output.getvalue()).decode("ascii")


@app.get("/")
async def home(request: Request, mode: str = "encode"):
    if mode not in ("encode", "decode", "evaluate"):
        mode = "encode"
    return render_page(request, mode)


@app.post("/encode")
async def encode(request: Request, image: UploadFile = File(...),
                 message: str = Form(...), passphrase: str = Form(...)):
    try:
        cover = await read_image(image)
        encrypted = encrypt_message(message, passphrase)
        stego = embed_payload(cover, encrypted)
        png_bytes = to_png_bytes(stego)
        if len(png_bytes) > MAX_RESULT_BYTES:
            raise ValueError("PNG hasil terlalu besar untuk Vercel. Gunakan gambar yang lebih kecil.")
        quality = compare_images(cover, stego)
        result = {
            "cover_preview": preview_data(cover),
            "stego_preview": preview_data(stego),
            "download_png": base64.b64encode(png_bytes).decode("ascii"),
            "message_bytes": len(message.encode("utf-8")),
            "capacity_bytes": maximum_message_bytes(capacity_bytes(cover)),
            "psnr": f"{quality['psnr']:.2f}",
            "ssim": f"{quality['ssim']:.5f}",
        }
        return render_page(request, "encode", result=result)
    except ValueError as exc:
        return render_page(request, "encode", error=str(exc), status_code=400)


@app.post("/decode")
async def decode(request: Request, image: UploadFile = File(...),
                 passphrase: str = Form(...)):
    try:
        stego = await read_image(image)
        message = decrypt_message(extract_payload(stego), passphrase)
        return render_page(request, "decode", result={"message": message, "preview": preview_data(stego)})
    except ValueError as exc:
        return render_page(request, "decode", error=str(exc), status_code=400)


@app.post("/evaluate")
async def run_evaluation(request: Request, image: UploadFile = File(...),
                         maximum_percent: int = Form(50)):
    try:
        cover = await read_image(image)
        rows = evaluate(cover, maximum_percent)
        csv_buffer = StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        csv_data = base64.b64encode(csv_buffer.getvalue().encode("utf-8-sig")).decode("ascii")
        charts = [
            {
                "size": row["Pesan (byte)"],
                "psnr": row["PSNR (dB)"],
                "psnr_width": min(100, round(row["PSNR (dB)"] / 60 * 100)) if math.isfinite(row["PSNR (dB)"]) else 100,
                "ssim": row["SSIM"],
                "ssim_width": min(100, round(row["SSIM"] * 100)),
            }
            for row in rows
        ]
        return render_page(request, "evaluate", result={
            "rows": rows,
            "charts": charts,
            "csv_data": csv_data,
            "recovered": sum(row["Pesan cocok"] for row in rows),
            "average_ssim": f"{sum(row['SSIM'] for row in rows) / len(rows):.5f}",
        })
    except ValueError as exc:
        return render_page(request, "evaluate", error=str(exc), status_code=400)
