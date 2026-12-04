# Glorified GDrive Kating

Starter project DDP1 Gasal 2026–2027. Aplikasi memakai Python (Flask), HTML/Jinja2, CSS, dan Supabase melalui SDK Python. Tidak ada JavaScript.

## Isi proyek
- Orang 1: autentikasi SSO UI/CAS, profil, Home Page, konfigurasi aplikasi.
- Orang 2: upload arsip/soal, Supabase Storage, katalog materi dan filter.
- Orang 3: setup kuis, pengerjaan, penilaian, hasil, serta timer yang divalidasi server.

## Menyiapkan Supabase
Buat tabel `users`, `materials`, dan `questions` sesuai rancangan kolom di `docs/SUPABASE_SCHEMA.md`. Buat bucket Storage bernama `arsip`. Atur kebijakan akses Supabase sesuai kebutuhan proyek sebelum deployment. Jangan pernah memasukkan service key ke repositori publik.

## Menjalankan lokal
1. Salin `.env.example` menjadi `.env` lalu isi konfigurasi.
2. Buat dan aktifkan virtual environment.
3. Instal dependensi: `pip install -r requirements.txt`.
4. Jalankan: `python app.py`.
5. Buka `http://127.0.0.1:5000`.

Mode demo login aktif secara default. Saat `DEMO_AUTH=false`, login menggunakan CAS SSO UI dan memerlukan URL publik/callback yang sesuai. Katalog dan upload memerlukan Supabase yang sudah dikonfigurasi.

## Catatan integrasi tim
- Ubah daftar mata kuliah contoh di `courses.py` sesuai daftar resmi.
- Sepakati nama bucket, kolom tabel, route, dan parameter sebelum menggabungkan branch.
- Masing-masing anggota bekerja di branch sendiri dan melakukan commit atas modulnya.
- `.env` tidak boleh di-commit. Gunakan environment variables pada layanan deployment.

## Branch yang disarankan
- Orang 1: `feat/auth-home`
- Orang 2: `feat/upload-materi`
- Orang 3: `feat/quiz-timer`
