# NanoPack Vision

Aplikasi web Streamlit (bahasa Indonesia) untuk merekomendasikan film kemasan nanokomposit,
membaca kesegaran dari warna indikator antosianin, dan menyimulasikan umur simpan.

> ⚠️ Semua data adalah **nilai simulasi edukatif**, bukan hasil uji laboratorium.
> **pH saja tidak menjamin keamanan pangan.**

## Isi folder
`app.py` (aplikasi), `produk.csv`, `film.csv`, `warna_ph.csv` (database), `requirements.txt` (daftar library), `README.md`.
Semua file harus berada di **satu folder yang sama** (root repositori).

## Rumus
- Skor film = Σ(bobot × skor film) / (Σ bobot × 5) × 100
- Umur simpan = umur_ref × Q10^((4 − suhu)/10) × faktor_film
- faktor_film = 1 + 0,05(O2 − 1) + 0,05(antimikroba − 1)

## Menjalankan di komputer (opsional)
```
pip install -r requirements.txt
streamlit run app.py
```

## Upload ke GitHub (tanpa perlu Git)
1. Buat akun di https://github.com lalu klik **+** → **New repository**.
2. Nama repositori: `nanopack-vision`, pilih **Public**, klik **Create repository**.
3. Klik **uploading an existing file**, seret ke-6 file (`app.py`, 3 CSV, `requirements.txt`, `README.md`) ke halaman tersebut.
4. Klik **Commit changes**. Pastikan file tampil di halaman utama repositori (bukan di dalam subfolder).

## Deploy di Streamlit Community Cloud
1. Buka https://share.streamlit.io lalu **Sign in with GitHub** (izinkan akses).
2. Klik **Create app** → **Deploy a public app from GitHub**.
3. Isi: Repository `username/nanopack-vision`, Branch `main`, Main file path `app.py`.
4. Klik **Deploy**, tunggu beberapa menit. Link aplikasi (`https://….streamlit.app`) bisa dikumpulkan sebagai tugas.

## Jika bermasalah
- *ModuleNotFoundError*: cek nama paket di `requirements.txt`.
- *File CSV tidak ditemukan*: pastikan CSV satu folder dengan `app.py`.
- Perubahan kode: edit file di GitHub → Commit; aplikasi akan diperbarui otomatis.
