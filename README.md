# SisipCitra

SisipCitra menyisipkan pesan teks terenkripsi ke gambar PNG. Algoritma Python di `core/` memakai Scrypt, AES-GCM, dan steganografi LSB pada kanal RGB. Ada dua antarmuka: FastAPI untuk Vercel (`app.py`) dan Streamlit untuk penggunaan lokal (`streamlit_app.py`).

## Fitur

- **Sisipkan Pesan:** unggah PNG, tulis pesan dan frasa sandi, bandingkan gambar, lalu unduh PNG hasil.
- **Baca Pesan:** unggah PNG hasil, masukkan frasa sandi, lalu ekstrak dan dekripsi pesan.
- **Evaluasi:** uji 10 ukuran pesan pada gambar yang sama; lihat PSNR, SSIM, kapasitas terpakai, keberhasilan ekstraksi, grafik, dan unduh CSV.

## Menjalankan versi Vercel di Windows

Python 3.12 direkomendasikan. Dari folder proyek:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8502
```

Buka `http://127.0.0.1:8502`. Hentikan server dengan Ctrl+C. Untuk menjalankan pengujian inti dan HTTP:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Menjalankan versi Streamlit lokal

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-streamlit.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Buka `http://127.0.0.1:8501`.

## Publikasi di Vercel

`app.py` mengekspor `app = FastAPI(...)`, yaitu entrypoint ASGI yang dibutuhkan Vercel. Untuk deploy dari GitHub:

1. Push perubahan terbaru. Pastikan root repositori berisi `app.py`, `templates/index.html`, `assets/`, `core/`, dan `requirements.txt`.
2. Di Vercel, pilih root directory repositori ini. Hapus Build Command atau Output Directory lama yang khusus untuk proyek frontend/Streamlit, lalu gunakan deteksi Python/FastAPI.
3. Gunakan Python 3.12 dari `.python-version`, deploy ulang, lalu buka URL hasil deploy.

Vercel Functions memiliki batas standar sekitar 4,5 MB untuk request dan response. Antarmuka Vercel membatasi gambar unggahan ke 3 MB dan PNG hasil ke 2,5 MB agar hasil unduhan yang dimasukkan ke halaman tidak melewati batas response. Gunakan Streamlit lokal untuk gambar lebih besar.

Pada server publik, gambar dan frasa sandi dari browser diproses di server. Gunakan data contoh untuk demonstrasi publik.

## Format data tersembunyi

Pesan diubah menjadi UTF-8 lalu dienkripsi AES-GCM. Frasa sandi diturunkan menjadi kunci 256-bit menggunakan Scrypt. Payload terdiri dari `magic` (4 byte), versi (1), panjang ciphertext (4), salt (16), nonce (12), dan ciphertext beserta tag autentikasi (16 byte). Header diikat sebagai *authenticated associated data* AES-GCM. Salt dan nonce baru dibuat acak untuk setiap penyisipan.

Kapasitas pesan adalah `floor(lebar × tinggi × 3 / 8) - 53` byte UTF-8. PNG palet warna dan abu-abu otomatis diubah ke RGB/RGBA 8-bit sebelum penyisipan; perhitungan PSNR/SSIM memakai gambar setelah konversi sebagai pembanding. Kanal alpha pada PNG RGBA tidak diubah. Hasil harus tetap PNG karena konversi ke JPEG atau pengolahan gambar lain dapat menghilangkan data tersembunyi.

## Batasan prototipe

- Menerima PNG RGB, RGBA, palet warna, abu-abu, atau hitam-putih. PNG 16-bit belum didukung.
- Batas unggahan 3 MB di Vercel, 15 MB di Streamlit lokal, dan 12 juta piksel untuk keduanya.
- Pesan berupa teks UTF-8. Tidak ada akun atau database.
- LSB tidak dirancang tahan terhadap analisis steganografi atau penyuntingan gambar. AES-GCM melindungi isi dan integritas pesan selama frasa sandi tidak diketahui pihak lain.
