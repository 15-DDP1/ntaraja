# Daftar mata kuliah Fasilkom UI (Ilmu Komputer, Sistem Informasi, Kecerdasan Artifisial)
# Sesuaikan lagi dengan Buku Pedoman Akademik / SIAK-NG kurikulum terbaru tim.
COURSES_BY_SEMESTER = {
    1: [
        # Umum / Ilkom
        "DDP 1",
        "Matematika Diskret 1",
        "Kalkulus 1",
        "PSD",
        # Sistem Informasi
        "Manajemen Bisnis",
        "Pengantar Sistem Informasi",
        "Matematika Dasar 1",
        # Kecerdasan Artifisial
        "Pengantar Kecerdasan Artifisial",
    ],
    2: [
        # Umum / Ilkom
        "DDP 2",
        "Matematika Diskret 2",
        "Kalkulus 2",
        "POK",
        # Sistem Informasi
        "Dasar-Dasar Akuntansi",
        "Manajemen Proses Bisnis",
        # Kecerdasan Artifisial
        "Pengantar Sains Data",
        "Logika Komputasional",
    ],
    3: [
        # Umum / Ilkom
        "SDA",
        "Aljabar Linear",
        "PBP",
        "Sistem Operasi",
        "Statistika dan Probabilitas",
        # Sistem Informasi
        "Sistem Interaksi",
        "Jaringan Komunikasi Data",
        # Kecerdasan Artifisial
        "Metode Numerik dan Optimasi",
        "Representasi Pengetahuan dan Penalaran",
    ],
    4: [
        # Umum / Ilkom
        "Basis Data",
        "TBA",
        "DAA",
        "RPL",
        "Pemrograman Lanjut",
        # Sistem Informasi
        "APSI",
        "Sistem Informasi Akuntansi",
        "Manajemen Proyek TI",
        # Kecerdasan Artifisial
        "Pembelajaran Mesin",
        "Sistem Cerdas",
        "Etika Kecerdasan Artifisial",
    ],
    5: [
        # Umum / Ilkom
        "Jaringan Komputer",
        "Kecerdasan Artifisial",
        "PPL",
        "Keamanan Informasi",
        # Sistem Informasi
        "APAP",
        "Sistem Enterprise",
        "Tata Kelola dan Audit TI",
        "Manajemen Layanan TI",
        # Kecerdasan Artifisial
        "Pembelajaran Mendalam",
        "Pemrosesan Bahasa Alami",
        "Visi Komputer",
        "Pembelajaran Penguatan",
    ],
    6: [
        # Umum / Wajib Fakultas
        "Komputer dan Masyarakat",
        "MPPI",
        # Sistem Informasi
        "Propensi",
        # Kecerdasan Artifisial
        "Rekayasa Sistem KA",
        "Proyek Kecerdasan Artifisial",
    ],
}


def get_semester_by_matkul(matkul):
    for semester, courses in COURSES_BY_SEMESTER.items():
        if matkul in courses:
            return semester
    return None