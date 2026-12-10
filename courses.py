"""Katalog S1 Fasilkom UI, berdasarkan halaman kurikulum masing-masing prodi.

https://cs.ui.ac.id/sarjana-ilmu-komputer/
https://cs.ui.ac.id/sarjana-sistem-informasi/
https://cs.ui.ac.id/sarjana-kecerdasan-artifisial/
"""

# Pertahankan nilai yang sudah dipakai arsip jika mata kuliahnya identik.
# KOMAS ditempatkan di semester 6 sesuai kebijakan katalog Ntaraja.
COURSES_BY_SEMESTER = {
    1: [
        "MPK Agama", "MPK Bahasa Inggris", "DDP 1", "Matematika Diskret 1",
        "Kalkulus 1", "PSD",  # Ilkom
        "Kalkulus", "Manajemen Bisnis", "Komunikasi Bisnis dan Teknis",  # SI
    ],
    2: [
        "MPK Terintegrasi", "DDP 2", "Matematika Diskret 2", "POK", "Kalkulus 2",
        "Dasar-Dasar Arsitektur Komputer", "Prinsip-Prinsip Sistem Informasi",
    ],
    3: [
        "PBP", "SDA", "Aljabar Linear", "Sistem Operasi", "Statistika dan Probabilitas",
        "Pengantar Sistem Operasi", "Pengantar Statistika",
    ],
    4: [
        "Basis Data", "Sistem Interaksi", "Pengantar Keamanan Perangkat Lunak",
        "TBA", "Pemrograman Lanjut", "Sistem Informasi Perusahaan dan Akuntansi",
        "Manajemen Proyek TI",
    ],
    5: [
        "Kecerdasan Artifisial dan Sains Data Dasar (Ilkom)", "Jaringan Komputer",
        "Analisis Numerik", "DAA", "RPL", "APAP",
        "Analisis dan Perancangan Sistem Informasi", "Manajemen Sistem Informasi",
        "Jaringan Komunikasi dan Data",
    ],
    6: [
        "MPPI", "PPL", "Propensi", "Kecerdasan Artifisial dan Sains Data Dasar (SI)",
        "Komputer dan Masyarakat",
    ],
}

# Padanan katalog lintas prodi. Nilai lama disertakan saat membaca arsip.
AI_ALIASES = {
    "Religion": "MPK Agama",
    "English": "MPK Bahasa Inggris",
    "Programming Foundations 1": "DDP 1",
    "Logic and Discrete Structures": "Matematika Diskret 1",
    "Univariate Calculus": "Kalkulus 1",
    "Integrated Character Development": "MPK Terintegrasi",
    "Programming Foundations 2": "DDP 2",
    "Multivariate Calculus": "Kalkulus 2",
    "Data Structures and Algorithms": "SDA",
    "Linear Structure": "Aljabar Linear",
    "Statistics and Probability": "Statistika dan Probabilitas",
    "Databases": "Basis Data",
    "Computer System Networks": "Jaringan Komputer",
    "Research Methodology and Scientific Writing": "MPPI",
}

# Yang tidak memiliki padanan langsung tampil sesudah semua mata kuliah umum.
AI_SPECIFIC = (
    "AI Ethics", "Data Science and Machine Learning",
    "Knowledge Representation and Reasoning", "Search and Optimization", "Deep Learning",
    "Computer Vision", "Natural Language Processing", "Generative AI",
    "Data Engineering Foundations", "Introduction to Computer Architecture and Operating Systems",
    "Architecture, Engineering, and Operations of AI Applications",
    "AI Product Design", "AI Product Development Project",
)


def canonical_course(name):
    return AI_ALIASES.get(name, name)


def stored_names(name):
    canonical = canonical_course(name)
    return [canonical, *(alias for alias, target in AI_ALIASES.items() if target == canonical)]


def get_semester_by_matkul(matkul):
    return next((sem for sem, names in COURSES_BY_SEMESTER.items() if canonical_course(matkul) in names), None)


def course_allowed(semester, matkul):
    return semester in COURSES_BY_SEMESTER and (
        canonical_course(matkul) in COURSES_BY_SEMESTER[semester] or matkul in AI_SPECIFIC
    )
