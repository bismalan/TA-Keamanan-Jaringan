# SisipCitra

Prototipe web full Python untuk menyisipkan pesan teks terenkripsi ke gambar PNG. Proyek ini menggabungkan kriptografi (Scrypt dan AES-GCM) dengan steganografi LSB pada kanal RGB.

## Fitur

- **Sisipkan Pesan:** unggah PNG, tulis pesan dan frasa sandi, lihat kapasitas serta perbandingan gambar, lalu unduh PNG hasil.
- **Baca Pesan:** unggah PNG hasil, masukkan frasa sandi, ekstrak dan dekripsi pesan.
- **Evaluasi:** jalankan 10 ukuran pesan pada gambar yang sama; lihat PSNR, SSIM, kapasitas terpakai, kecocokan pesan, grafik, dan unduh CSV.

## Menjalankan di Windows

Python 3.12 direkomendasikan. Dari folder proyek ini:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Buka alamat lokal yang ditampilkan Streamlit (biasanya `http://localhost:8501`). Untuk pengujian inti:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Format data tersembunyi

Pesan diubah menjadi UTF-8 lalu dienkripsi AES-GCM. Frasa sandi diturunkan menjadi kunci 256-bit menggunakan Scrypt. Payload terdiri dari `magic` (4 byte), versi (1), panjang ciphertext (4), salt (16), nonce (12), dan ciphertext beserta tag autentikasi (16 byte). Header diikat sebagai *authenticated associated data* AES-GCM. Salt dan nonce baru dibuat secara acak untuk setiap penyisipan.

Kapasitas yang ditampilkan adalah `floor(lebar × tinggi × 3 / 8) - 53` byte pesan UTF-8. PNG palet warna dan abu-abu otomatis diubah ke RGB/RGBA 8-bit sebelum penyisipan; ukuran piksel tetap. Perhitungan PSNR/SSIM memakai gambar setelah konversi ini sebagai pembanding. Kanal alpha pada PNG RGBA tidak diubah. Hasil harus tetap berupa PNG; konversi ke JPEG atau pengolahan gambar lain dapat menghilangkan data tersembunyi.

## Batasan prototipe

- Menerima PNG RGB, RGBA, palet warna, abu-abu, atau hitam-putih. PNG 16-bit belum didukung. Batas file 15 MB dan 12 juta piksel.
- Pesan berupa teks UTF-8. Tidak ada akun, database, atau pengiriman pesan melalui jaringan.
- LSB menyembunyikan data, tetapi tidak dirancang tahan terhadap analisis steganografi atau penyuntingan gambar. AES-GCM melindungi isi dan integritas pesan selama frasa sandi tidak diketahui pihak lain.
- Jalankan secara lokal untuk demonstrasi. Jika aplikasi dideploy ke server, gambar dan frasa sandi yang dimasukkan lewat browser akan diproses di server tersebut.
