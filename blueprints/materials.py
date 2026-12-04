import uuid
from pathlib import Path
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
        return render_template("upload.html", categories=CATEGORIES,
                               question_types=QUESTION_TYPES,
                               courses_by_semester=COURSES_BY_SEMESTER,
                               selected_matkul=request.args.get("matkul", ""),
                               selected_jenis=request.args.get("jenis", "Materi"),
                               mode=request.args.get("mode", "arsip"))

    mode = request.form.get("mode", "arsip")
    title = request.form.get("judul", "").strip()
    matkul = request.form.get("matkul", "").strip()
    bab = request.form.get("bab", "").strip() or None
    semester_raw = request.form.get("semester", "").strip()
    jenis = request.form.get("jenis", "Materi")
    file_obj = request.files.get("file")
    if jenis not in CATEGORIES or not matkul or not title:
        flash("Judul, mata kuliah, dan kategori harus diisi.", "error")
        return redirect(url_for("materials.upload"))
    if not semester_raw.isdigit():
        semester = get_semester_by_matkul(matkul)
    else:
        semester = int(semester_raw)
    if semester not in COURSES_BY_SEMESTER or matkul not in COURSES_BY_SEMESTER.get(semester, []):
        flash("Mata kuliah tidak sesuai dengan semester yang dipilih.", "error")
        return redirect(url_for("materials.upload"))
    if mode == "arsip" and (not file_obj or not file_obj.filename):
        flash("Pilih file arsip yang akan diunggah.", "error")
        return redirect(url_for("materials.upload"))
    if mode == "soal" and request.form.get("pertanyaan", "").strip() == "":
        flash("Pertanyaan harus diisi.", "error")
        return redirect(url_for("materials.upload", mode="soal"))

    try:
        client = get_supabase_client()
        stored = _store_file(file_obj, matkul) if file_obj and file_obj.filename else None
        file_path, file_url = stored if stored else (None, None)
        material_id = None
        if stored or mode == "arsip":
            material = client.table("materials").insert({
                "judul": title, "kategori": jenis, "semester": semester,
                "matkul": matkul, "bab": bab,
                "can_be_quiz": request.form.get("can_be_quiz") == "on",
                "file_path": file_path, "file_url": file_url,
                "uploaded_by": session.get("user_id"),
            }).execute().data
            material_id = material[0]["id"] if material else None
        if mode == "soal":
            tipe_soal = request.form.get("tipe_soal", "PG")
            if tipe_soal not in QUESTION_TYPES:
                raise ValueError("Jenis soal tidak dikenal.")
            opsi = {letter: request.form.get(f"opsi_{letter}", "").strip()
                    for letter in ["A", "B", "C", "D"]}
            client.table("questions").insert({
                "material_id": material_id, "matkul": matkul, "bab": bab,
                "tipe_soal": tipe_soal,
                "pertanyaan": request.form.get("pertanyaan", "").strip(),
                "opsi_pg": opsi if tipe_soal == "PG" else None,
                "kunci_jawaban": request.form.get("kunci_jawaban", "").strip() or None,
                "pembahasan": request.form.get("pembahasan", "").strip() or None,
            }).execute()
        flash("Data berhasil diunggah.", "success")
        return redirect(url_for("materials.list_materials", matkul=matkul))
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        current_app.logger.exception("Upload failed")
        flash("Upload gagal. Periksa koneksi Storage dan tabel Supabase.", "error")
    return redirect(url_for("materials.upload", matkul=matkul, mode=mode, jenis=jenis))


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
        if filters["matkul"]: query = query.eq("matkul", filters["matkul"])
        if filters["bab"]: query = query.ilike("bab", f"%{filters['bab']}%")
        if filters["kategori"] in CATEGORIES: query = query.eq("kategori", filters["kategori"])
        if filters["can_be_quiz"]: query = query.eq("can_be_quiz", True)
        materials = query.execute().data or []
    except Exception:
        current_app.logger.exception("Materials query failed")
        materials = []
        flash("Katalog belum dapat dimuat. Periksa koneksi Supabase.", "error")
    return render_template("materials.html", materials=materials, filters=filters,
                           categories=CATEGORIES, courses_by_semester=COURSES_BY_SEMESTER)
