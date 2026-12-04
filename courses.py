# Daftar ini contoh awal. Ganti dengan daftar mata kuliah resmi tim.
COURSES_BY_SEMESTER = {
    1: ["DDP 1", "Matematika Diskret 1", "Kalkulus 1", "PSD"],
    2: ["DDP 2", "Matematika Diskret 2", "Kalkulus 2", "POK"],
    3: ["SDA", "Aljabar Linear", "PBP", "Sistem Operasi"],
    4: ["Basis Data", "TBA", "DAA", "RPL"],
    5: ["Jaringan Komputer", "Kecerdasan Artifisial", "PPL", "Keamanan Informasi"],
}


def get_semester_by_matkul(matkul):
    for semester, courses in COURSES_BY_SEMESTER.items():
        if matkul in courses:
            return semester
    return None
