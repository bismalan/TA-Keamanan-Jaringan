"""SisipCitra: encrypted text hidden in PNG images with LSB steganography."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from core.crypto import decrypt_message, encrypt_message
from core.evaluation import evaluate
from core.metrics import compare_images
from core.payload import maximum_message_bytes
from core.steganography import (
    capacity_bytes,
    embed_payload,
    extract_payload,
    load_png,
    to_png_bytes,
)

st.set_page_config(page_title="SisipCitra — Secure Image Lab", page_icon="◈", layout="wide")
styles = (Path(__file__).parent / "assets" / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{styles}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="brand-bar">
      <div class="brand"><span class="brand-mark">◈</span> SISIPCITRA</div>
      <div class="brand-meta">SECURE IMAGE LAB / 2026</div>
    </div>
    <section class="hero">
      <div class="hero-copy">
        <div class="eyebrow">KRIPTOGRAFI × STEGANOGRAFI</div>
        <h1>Rahasia di balik<br><span>setiap piksel.</span></h1>
        <p>Enkripsi pesanmu, sisipkan ke dalam gambar, lalu bagikan hasilnya
        sebagai PNG. Semua langkahnya bisa diuji dan diukur di satu tempat.</p>
        <div class="hero-tags">
          <span>AES-GCM</span><span>LSB PNG</span><span>FULL PYTHON</span>
        </div>
      </div>
      <div class="hero-art" aria-hidden="true">
        <div class="art-orbit"></div>
        <div class="art-card">
          <div class="art-card-top"><span>SISIPCITRA / PNG</span><span></span></div>
          <div class="art-lock">◈</div>
          <div class="art-bits">
            <i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i>
          </div>
          <div class="art-caption">ENCRYPTED DATA INSIDE</div>
        </div>
        <div class="art-float">● &nbsp; MESSAGE SECURED</div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)


def section_intro(kicker: str, title: str, description: str, number: str) -> None:
    st.markdown(
        f"""
        <div class="section-heading">
          <div>
            <div class="section-kicker">{kicker}</div>
            <h2>{title}</h2>
            <p>{description}</p>
          </div>
          <div class="section-number">{number}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def empty_preview(title: str, description: str, bottom: str) -> None:
    st.markdown(
        f"""
        <div class="preview-empty">
          <div class="preview-glyph">◈</div>
          <div><h3>{title}</h3><p>{description}</p></div>
          <div class="preview-bottom">{bottom}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _read_image(uploaded_file):
    if uploaded_file is None:
        return None
    return load_png(uploaded_file.getvalue())


embed_tab, read_tab, evaluation_tab = st.tabs(
    ["01  SISIPKAN PESAN", "02  BACA PESAN", "03  EVALUASI"]
)

with embed_tab:
    section_intro(
        "LANGKAH 01 / ENCODE",
        "Sisipkan pesan ke gambar.",
        "Pilih gambar, tulis pesan, dan buat frasa sandi. Kami akan mengenkripsi pesan sebelum menyisipkannya.",
        "01",
    )
    st.markdown(
        """
        <div class="workflow">
          <div class="workflow-step"><b>01</b> PILIH GAMBAR PNG</div>
          <div class="workflow-step"><b>02</b> TULIS PESAN &amp; KUNCI</div>
          <div class="workflow-step"><b>03</b> UNDUH HASIL</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    form_col, preview_col = st.columns([1.04, .96], gap="large")
    with form_col:
        st.markdown('<div class="card-label">INPUT / PESAN BARU</div>', unsafe_allow_html=True)
        cover_upload = st.file_uploader("Gambar sampul (PNG)", type=["png"], key="cover")
        st.caption("PNG warna palet dan abu-abu akan disiapkan otomatis untuk penyisipan.")
        message = st.text_area("Pesan rahasia", height=145, placeholder="Tulis pesan yang akan disisipkan…")
        password = st.text_input("Frasa sandi", type="password", key="embed_password")
        submit_embed = st.button("ENKRIPSI & SISIPKAN  →", type="primary", use_container_width=True)
    with preview_col:
        st.markdown('<div class="card-label">PREVIEW / GAMBAR SAMPUL</div>', unsafe_allow_html=True)
        if cover_upload is not None:
            try:
                cover_preview = _read_image(cover_upload)
                st.image(cover_preview, caption="Gambar yang akan dipakai", use_container_width=True)
                st.caption(
                    f"{cover_preview.width} × {cover_preview.height} piksel · "
                    f"kapasitas pesan maksimum sekitar "
                    f"{maximum_message_bytes(capacity_bytes(cover_preview)):,} byte UTF-8"
                )
            except ValueError as exc:
                st.error(str(exc))
        else:
            empty_preview(
                "Gambar akan tampil di sini.",
                "Unggah PNG untuk melihat pratinjau dan kapasitas pesan yang bisa disisipkan.",
                "PNG  /  RGB  /  LSB",
            )
    if submit_embed:
        if cover_upload is None:
            st.error("Pilih gambar PNG terlebih dahulu.")
        elif not message or not password:
            st.error("Isi pesan dan frasa sandi terlebih dahulu.")
        else:
            try:
                cover = _read_image(cover_upload)
                encrypted = encrypt_message(message, password)
                result = embed_payload(cover, encrypted)
                result_bytes = to_png_bytes(result)
                quality = compare_images(cover, result)
                st.markdown('<div class="section-kicker">OUTPUT / BERHASIL</div>', unsafe_allow_html=True)
                st.success("Pesan berhasil dienkripsi dan disisipkan. Unduh PNG hasil di bawah.")
                original_col, stego_col = st.columns(2, gap="large")
                with original_col:
                    st.image(cover, caption="Sebelum penyisipan", use_container_width=True)
                with stego_col:
                    st.image(result, caption="Sesudah penyisipan", use_container_width=True)
                m1, m2, m3 = st.columns(3)
                m1.metric("Pesan", f"{len(message.encode('utf-8')):,} byte")
                m2.metric("PSNR", f"{quality['psnr']:.2f} dB")
                m3.metric("SSIM", f"{quality['ssim']:.5f}")
                st.download_button(
                    "UNDUH PNG BERISI PESAN  ↓",
                    data=result_bytes,
                    file_name="sisipcitra-hasil.png",
                    mime="image/png",
                    type="primary",
                    on_click="ignore",
                )
            except ValueError as exc:
                st.error(str(exc))

with read_tab:
    section_intro(
        "LANGKAH 02 / DECODE",
        "Temukan pesan tersembunyi.",
        "Unggah PNG hasil penyisipan dan masukkan frasa sandi yang sama untuk membuka pesannya.",
        "02",
    )
    read_col, image_col = st.columns([1.04, .96], gap="large")
    with read_col:
        st.markdown('<div class="card-label">INPUT / BACA PESAN</div>', unsafe_allow_html=True)
        stego_upload = st.file_uploader("Gambar hasil (PNG)", type=["png"], key="stego")
        st.caption("Gunakan PNG hasil asli. Penyuntingan atau konversi ke JPEG dapat merusak data tersembunyi.")
        read_password = st.text_input("Frasa sandi", type="password", key="read_password")
        submit_read = st.button("EKSTRAK & DEKRIPSI  →", type="primary", use_container_width=True)
    with image_col:
        st.markdown('<div class="card-label">PREVIEW / FILE HASIL</div>', unsafe_allow_html=True)
        if stego_upload is not None:
            try:
                st.image(_read_image(stego_upload), caption="Gambar yang akan dibaca", use_container_width=True)
            except ValueError as exc:
                st.error(str(exc))
        else:
            empty_preview(
                "Pesan menunggu untuk dibuka.",
                "Setelah kamu mengunggah gambar hasil, pratinjaunya akan muncul di sini.",
                "EXTRACT  /  AUTHENTICATE  /  DECRYPT",
            )
    if submit_read:
        if stego_upload is None:
            st.error("Pilih gambar PNG terlebih dahulu.")
        elif not read_password:
            st.error("Isi frasa sandi terlebih dahulu.")
        else:
            try:
                stego = _read_image(stego_upload)
                recovered = decrypt_message(extract_payload(stego), read_password)
                st.markdown('<div class="section-kicker">OUTPUT / PESAN TERBUKA</div>', unsafe_allow_html=True)
                st.success("Pesan berhasil diekstrak dan diverifikasi.")
                st.text_area("Pesan hasil dekripsi", value=recovered, height=160, disabled=True)
            except ValueError as exc:
                st.error(str(exc))

with evaluation_tab:
    section_intro(
        "LANGKAH 03 / ANALYZE",
        "Ukur setiap perubahan.",
        "Jalankan 10 ukuran pesan pada gambar yang sama untuk melihat kualitas visual dan keberhasilan ekstraksi.",
        "03",
    )
    eval_input_col, eval_info_col = st.columns([1.04, .96], gap="large")
    with eval_input_col:
        st.markdown('<div class="card-label">INPUT / PERCOBAAN</div>', unsafe_allow_html=True)
        eval_upload = st.file_uploader("Gambar sampul pengujian (PNG)", type=["png"], key="evaluation")
        max_percent = st.slider("Ukuran pesan terbesar terhadap kapasitas gambar", 10, 90, 50, step=10)
        submit_evaluation = st.button("JALANKAN 10 PENGUJIAN  →", type="primary", use_container_width=True)
    with eval_info_col:
        st.markdown(
            """
            <div class="info-card">
              <span class="mini-label">APA YANG DIUKUR?</span>
              <h3>10 pesan. 1 gambar.</h3>
              <p>Setiap hasil disimpan sebagai PNG, lalu dibaca kembali untuk memastikan isi pesan pulih tepat sama.</p>
              <div class="rule"></div>
              <p><strong>PSNR</strong> menunjukkan tingkat perubahan piksel. <strong>SSIM</strong> mengukur kemiripan struktur gambar.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    if submit_evaluation:
        if eval_upload is None:
            st.error("Pilih gambar sampul pengujian terlebih dahulu.")
        else:
            try:
                image = _read_image(eval_upload)
                with st.spinner("Menjalankan pengujian…"):
                    rows = evaluate(image, max_percent)
                frame = pd.DataFrame(rows)
                st.markdown('<div class="section-kicker">HASIL / ANALISIS</div>', unsafe_allow_html=True)
                st.success(f"{len(rows)} pengujian selesai; {sum(row['Pesan cocok'] for row in rows)} pesan pulih tepat sama.")
                metric1, metric2, metric3 = st.columns(3)
                metric1.metric("Percobaan", str(len(rows)))
                metric2.metric("Pesan pulih", str(sum(row["Pesan cocok"] for row in rows)))
                metric3.metric("SSIM rata-rata", f"{frame['SSIM'].mean():.5f}")
                st.dataframe(frame, hide_index=True, use_container_width=True)
                chart_col1, chart_col2 = st.columns(2, gap="large")
                with chart_col1:
                    st.markdown("**PSNR terhadap ukuran pesan**")
                    st.line_chart(frame.set_index("Pesan (byte)")[["PSNR (dB)"]])
                with chart_col2:
                    st.markdown("**SSIM terhadap ukuran pesan**")
                    st.line_chart(frame.set_index("Pesan (byte)")[["SSIM"]])
                st.download_button(
                    "UNDUH HASIL CSV  ↓",
                    data=frame.to_csv(index=False).encode("utf-8-sig"),
                    file_name="sisipcitra-evaluasi.csv",
                    mime="text/csv",
                    on_click="ignore",
                )
            except ValueError as exc:
                st.error(str(exc))

st.markdown(
    """
    <div class="footer-note">
      <strong>SISIPCITRA / SECURE IMAGE LAB</strong><br>
      Prototipe pembelajaran. Enkripsi melindungi isi pesan; LSB menyembunyikan
      keberadaannya dalam PNG, tetapi tidak tahan terhadap penyuntingan gambar atau konversi ke JPEG.
    </div>
    """,
    unsafe_allow_html=True,
)
