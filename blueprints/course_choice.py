def selected_course(data):
    semester = data.get("semester", "")
    return data.get(f"matkul_{semester}", data.get("matkul", "")).strip()
