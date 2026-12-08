import uuid
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER, get_semester_by_matkul
from supabase_client import get_bucket_name, get_supabase_client

materials_bp = Blueprint("materials", __name__)
ALLOWED_EXTENSIONS = {"pdf", "ppt", "pptx", "doc", "docx", "png", "jpg", "jpeg"}
CATEGORIES = ["Materi", "Quiz", "UTS", "UAS"]
QUESTION_TYPES = ["PG", "Essay"]


def _allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _empty_question():
    return {
        "tipe_soal": "PG",
        "kunci_jawaban": "",
        "pertanyaan": "",
        "opsi_A": "",
        "opsi_B": "",
        "opsi_C": "",
        "opsi_D": "",
        "pembahasan": "",
    }


def _extract_questions_from_form(form):
    tipe_list = form.getlist("tipe_soal")
    kunci_list = form.getlist("kunci_jawaban")
    pertanyaan_list = form.getlist("pertanyaan")
    opsi_a_list = form.getlist("opsi_A")
    opsi_b_list = form.getlist("opsi_B")
    opsi_c_list = form.getlist("opsi_C")
    opsi_d_list = form.getlist("opsi_D")
    pembahasan_list = form.getlist("pembahasan")

    count = max(
        len(tipe_list),
        len(kunci_list),
        len(pertanyaan_list),
        len(opsi_a_list),
        len(opsi_b_list),
        len(opsi_c_list),
        len(opsi_d_list),
        len(pembahasan_list),
        1,
    )

    questions = []
    for i in range(count):
        questions.append({
            "tipe_soal": tipe_list[i] if i < len(tipe_list) else "PG",
            "kunci_jawaban": kunci_list[i] if i < len(kunci_list) else "",
            "pertanyaan": pertanyaan_list[i] if i < len(pertanyaan_list) else "",
            "opsi_A": opsi_a_list[i] if i < len(opsi_a_list) else "",
            "opsi_B": opsi_b_list[i] if i < len(opsi_b_list) else "",
            "opsi_C": opsi_c_list[i] if i < len(opsi_c_list) else "",
            "opsi_D": opsi_d_list[i] if i < len(opsi_d_list) else "",
            "pembahasan": pembahasan_list[i] if i < len(pembahasan_list) else "",
        })
    return questions


def _render_upload(mode, form_data, questions):
    return render_template(
        "upload.html",
        categories=CATEGORIES,
        question_types=QUESTION_TYPES,
        courses_by_semester=COURSES_BY_SEMESTER,
        selected_matkul=form_data.get("matkul", ""),
        selected_jenis=form_data.get("jenis", "Materi"),
        mode=mode,
        form_data=form_data,
        questions=questions,
    )


def _store_file(file_obj, matkul):
    if not file_obj or not file_obj.filename:
        return None
    if not _allowed(file_obj.filename):
        raise ValueError("Format file tidak didukung.")
    safe_name = secure_filename(file_obj.filename)
    folder = secure_filename(matkul) or "umum"
    path = f"{folder}/{uuid.uuid4().hex}_{safe_name}"
    content = file_obj.read()
    client = get_supabase_client()
    client.storage.from_(get_bucket_name()).upload(
        path, content,
        file_options={"content-type": file_obj.mimetype or "application/octet-stream"},
    )
    public_url = client.storage.from_(get_bucket_name()).get_public_url(path)
    if isinstance(public_url, dict):
        public_url = public_url.get("publicUrl") or public_url.get("publicURL")
    return path, public_url


@materials_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "GET":
        selected_matkul = request.args.get("matkul", "").strip()
        selected_jenis = request.args.get("jenis", "Materi")
        inferred_semester = get_semester_by_matkul(selected_matkul) if selected_matkul else None
        form_data = {
            "judul": "",
            "jenis": selected_jenis,
            "semester": str(inferred_semester) if inferred_semester else "",
            "matkul": selected_matkul,
            "bab": "",
            "can_be_quiz": False,
        }
        return _render_upload(
            mode=request.args.get("mode", "arsip"),
            form_data=form_data,
            questions=[_empty_question()],
        )

    mode = request.form.get("mode", "arsip")
    action = request.form.get("action", "submit")
    form_data = {
        "judul": request.form.get("judul", ""),
        "jenis": request.form.get("jenis", "Materi"),
        "semester": request.form.get("semester", ""),
        "matkul": request.form.get("matkul", ""),
        "bab": request.form.get("bab", ""),
        "can_be_quiz": request.form.get("can_be_quiz") == "on",
    }
    questions = _extract_questions_from_form(request.form) if mode == "soal" else [_empty_question()]

    if mode == "soal" and action == "add_question":
        questions.append(_empty_question())
        return _render_upload(mode, form_data, questions)

    if mode == "soal" and action.startswith("remove_question_"):
        idx_raw = action.removeprefix("remove_question_")
        if idx_raw.isdigit() and len(questions) > 1:
            idx = int(idx_raw)
            if 0 <= idx < len(questions):
                questions.pop(idx)
        return _render_upload(mode, form_data, questions)

    title = form_data["judul"].strip()
    matkul = form_data["matkul"].strip()
    bab = form_data["bab"].strip() or None
    semester_raw = form_data["semester"].strip()
    jenis = form_data["jenis"]
    file_obj = request.files.get("file")

    if jenis not in CATEGORIES or not matkul or not title:
        flash("Judul, mata kuliah, dan kategori harus diisi.", "error")
        return _render_upload(mode, form_data, questions)

    if not semester_raw.isdigit():
        semester = get_semester_by_matkul(matkul)
    else:
        semester = int(semester_raw)

    if semester not in COURSES_BY_SEMESTER or matkul not in COURSES_BY_SEMESTER.get(semester, []):
        flash("Mata kuliah tidak sesuai dengan semester yang dipilih.", "error")
        return _render_upload(mode, form_data, questions)

    if mode == "arsip" and (not file_obj or not file_obj.filename):
        flash("Pilih file arsip yang akan diunggah.", "error")
        return _render_upload(mode, form_data, questions)

    if mode == "soal":
        for idx, q in enumerate(questions, start=1):
            if not q["pertanyaan"].strip():
                flash(f"Pertanyaan pada Soal #{idx} harus diisi.", "error")
                return _render_upload(mode, form_data, questions)
            if q["tipe_soal"] not in QUESTION_TYPES:
                flash(f"Jenis soal pada Soal #{idx} tidak dikenal.", "error")
                return _render_upload(mode, form_data, questions)

    try:
        client = get_supabase_client()
        stored = _store_file(file_obj, matkul) if file_obj and file_obj.filename else None
        file_path, file_url = stored if stored else (None, None)
        material_id = None

        if stored or mode == "arsip":
            material = client.table("materials").insert({
                "judul": title,
                "kategori": jenis,
                "semester": semester,
                "matkul": matkul,
                "bab": bab,
                "can_be_quiz": form_data["can_be_quiz"],
                "file_path": file_path,
                "file_url": file_url,
                "uploaded_by": session.get("user_id"),
            }).execute().data
            material_id = material[0]["id"] if material else None

        if mode == "soal":
            rows = []
            for q in questions:
                tipe_soal = q["tipe_soal"]
                opsi = {
                    letter: q[f"opsi_{letter}"].strip()
                    for letter in ["A", "B", "C", "D"]
                }
                rows.append({
                    "material_id": material_id,
                    "matkul": matkul,
                    "bab": bab,
                    "tipe_soal": tipe_soal,
                    "pertanyaan": q["pertanyaan"].strip(),
                    "opsi_pg": opsi if tipe_soal == "PG" else None,
                    "kunci_jawaban": q["kunci_jawaban"].strip() or None,
                    "pembahasan": q["pembahasan"].strip() or None,
                })
            client.table("questions").insert(rows).execute()
            flash(f"{len(rows)} soal berhasil diunggah.", "success")
        else:
            flash("Data berhasil diunggah.", "success")

        return redirect(url_for("materials.list_materials", matkul=matkul))
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        current_app.logger.exception("Upload failed")
        flash("Upload gagal. Periksa koneksi Storage dan tabel Supabase.", "error")

    return _render_upload(mode, form_data, questions)


@materials_bp.route("/materi")
@login_required
def list_materials():
    filters = {
        "matkul": request.args.get("matkul", "").strip(),
        "bab": request.args.get("bab", "").strip(),
        "kategori": request.args.get("kategori", "").strip(),
        "can_be_quiz": request.args.get("can_be_quiz") == "1",
    }
    try:
        query = get_supabase_client().table("materials").select("*").order("created_at", desc=True)
        if filters["matkul"]:
            query = query.eq("matkul", filters["matkul"])
        if filters["bab"]:
            query = query.ilike("bab", f"%{filters['bab']}%")
        if filters["kategori"] in CATEGORIES:
            query = query.eq("kategori", filters["kategori"])
        if filters["can_be_quiz"]:
            query = query.eq("can_be_quiz", True)
        materials = query.execute().data or []
    except Exception:
        current_app.logger.exception("Materials query failed")
        materials = []
        flash("Katalog belum dapat dimuat. Periksa koneksi Supabase.", "error")
    return render_template(
        "materials.html",
        materials=materials,
        filters=filters,
        categories=CATEGORIES,
        courses_by_semester=COURSES_BY_SEMESTER,
    )