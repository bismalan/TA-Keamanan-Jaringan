"""Image quality metrics for identical-size RGB/RGBA images."""

from __future__ import annotations

import numpy as np
from PIL import Image
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


def compare_images(original: Image.Image, stego: Image.Image) -> dict[str, float]:
    if original.size != stego.size or original.mode != stego.mode:
        raise ValueError("Kedua gambar harus memiliki ukuran dan mode warna yang sama.")
    if min(original.size) < 7:
        raise ValueError("Gambar harus berukuran minimal 7 × 7 piksel untuk SSIM.")
    before = np.asarray(original)[:, :, :3]
    after = np.asarray(stego)[:, :, :3]
    psnr = float(peak_signal_noise_ratio(before, after, data_range=255))
    ssim = float(structural_similarity(before, after, data_range=255, channel_axis=2))
    return {"psnr": psnr, "ssim": ssim}
