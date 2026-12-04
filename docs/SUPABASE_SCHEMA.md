# Rancangan skema Supabase

Buat tabel berikut melalui Supabase Dashboard atau SQL Editor, lalu sesuaikan dengan kebutuhan dosen/tim. Kolom identitas pengguna mengikuti username SSO UI; jika memakai UUID, sepakati dan ubah seluruh kode yang merujuk `users.id`.

## users
- `id` text, primary key
- `nama` text, not null
- `jurusan` text, not null
- `angkatan` integer, not null

## materials
- `id` bigint/generated identity atau UUID, primary key
- `judul` text, not null
- `kategori` text, not null
- `semester` integer, not null
- `matkul` text, not null
- `bab` text, nullable
- `can_be_quiz` boolean, default false
- `file_path` text, nullable
- `file_url` text, nullable
- `uploaded_by` text, nullable
- `created_at` timestamptz, default now()

## questions
- `id` bigint/generated identity atau UUID, primary key
- `material_id` gunakan tipe yang sama dengan `materials.id`, nullable
- `matkul` text, not null
- `bab` text, nullable
- `tipe_soal` text, not null (`PG` atau `Essay`)
- `pertanyaan` text, not null
- `opsi_pg` jsonb, nullable
- `kunci_jawaban` text, nullable
- `pembahasan` text, nullable

Pastikan tipe `id` dan `material_id` cocok dengan skema aktual. Tabel perlu dapat diakses dari backend sesuai policy/RLS yang disepakati. Jika file akan dibuka langsung lewat `file_url`, bucket harus public; untuk bucket private gunakan signed URL di backend.
