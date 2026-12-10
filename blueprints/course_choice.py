from courses import canonical_course


def selected_course(data):
    semester = data.get("semester", "")
    return canonical_course(data.get(f"matkul_{semester}", data.get("matkul", "")).strip())
