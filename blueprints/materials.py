import re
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
        path,
        content,
        file_options={"content-type": file_obj.mimetype or "application/octet-stream"},
    )
    public_url = client.storage.from_(get_bucket_name()).get_public_url(path)
    if isinstance(public_url, dict):
        public_url = public_url.get("publicUrl") or public_url.get("publicURL")
    return path, public_url


def _extract_year(item):
    judul = item.get("judul") or ""
    match = re.search(r"\b(20\d{2})\b", judul)
    if match:
        return match.group(1)
    created = str(item.get("created_at") or "")
    if len(created) >= 4 and created[:4].isdigit():
        return created[:4]
    return ""


@materials_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "GET":
        return render_template(
            "upload.html",
            categories=CATEGORIES,
            question_types=QUESTION_TYPES,
            courses_by_semester=COURSES_BY_SEMESTER,
            selected_matkul=request.args.get("matkul", ""),
            selected_jenis=request.args.get("jenis", "Materi"),
            mode=request.args.get("mode", "arsip"),
            form_data={},
        )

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
        can_be_quiz = request.form.get("can_be_quiz") == "on" or mode == "soal"

        if stored or mode == "arsip":
            material = client.table("materials").insert({
                "judul": title,
                "kategori": jenis,
                "semester": semester,
                "matkul": matkul,
                "bab": bab,
                "can_be_quiz": can_be_quiz,
                "file_path": file_path,
                "file_url": file_url,
                "uploaded_by": session.get("user_id"),
            }).execute().data
            material_id = material[0]["id"] if material else None

        if mode == "soal":
            tipe_soal = request.form.get("tipe_soal", "PG")
            if tipe_soal not in QUESTION_TYPES:
                raise ValueError("Jenis soal tidak dikenal.")
            opsi = {
                letter: request.form.get(f"opsi_{letter}", "").strip()
                for letter in ["A", "B", "C", "D"]
            }
            client.table("questions").insert({
                "material_id": material_id,
                "matkul": matkul,
                "bab": bab,
                "tipe_soal": tipe_soal,
                "pertanyaan": request.form.get("pertanyaan", "").strip(),
                "opsi_pg": opsi if tipe_soal == "PG" else None,
                "kunci_jawaban": request.form.get("kunci_jawaban", "").strip() or None,
                "pembahasan": request.form.get("pembahasan", "").strip() or None,
            }).execute()

        flash("Data berhasil diunggah.", "success")
        return redirect(url_for("materials.list_materials"))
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
        "q": request.args.get("q", "").strip(),
        "matkul": request.args.get("matkul", "").strip(),
        "kategori": request.args.get("kategori", "").strip(),
        "tahun": request.args.get("tahun", "").strip(),
        "semester": request.args.get("semester", "").strip(),
        "answer_key": request.args.get("answer_key", "").strip(),
        "sort": request.args.get("sort", "newest").strip() or "newest",
    }

    available_years = []
    try:
        client = get_supabase_client()
        is_oldest = filters["sort"] == "oldest"
        query = client.table("materials").select("*").order("created_at", desc=not is_oldest)

        if filters["matkul"]:
            query = query.eq("matkul", filters["matkul"])
        if filters["kategori"] in CATEGORIES:
            query = query.eq("kategori", filters["kategori"])
        if filters["semester"].isdigit():
            query = query.eq("semester", int(filters["semester"]))

        raw_materials = query.execute().data or []

        # Cek soal yang memiliki kunci jawaban di tabel questions
        ids_with_key = set()
        try:
            q_rows = client.table("questions").select("material_id, kunci_jawaban").execute().data or []
            for row in q_rows:
                if row.get("material_id") and row.get("kunci_jawaban"):
                    ids_with_key.add(row["material_id"])
        except Exception:
            pass

        # Ambil nama pengunggah dari tabel users (opsional jika tersedia)
        user_names = {}
        try:
            u_rows = client.table("users").select("id, full_name, username").execute().data or []
            for u in u_rows:
                user_names[u["id"]] = u.get("full_name") or u.get("username") or "Mahasiswa UI"
        except Exception:
            pass

        years_set = {str(y) for y in range(2022, 2027)}
        enriched = []
        for item in raw_materials:
            yr = _extract_year(item)
            if yr:
                years_set.add(yr)
            has_key = bool(item.get("can_be_quiz")) or (item.get("id") in ids_with_key)
            item["display_year"] = yr
            item["has_answer_key"] = has_key
            item["uploader_name"] = user_names.get(item.get("uploaded_by"), "Mahasiswa UI")
            enriched.append(item)

        available_years = sorted(years_set, reverse=True)

        # Terapkan filter lanjutan (pencarian judul/bab, tahun, dan status answer key)
        materials = []
        q_lower = filters["q"].lower()
        for item in enriched:
            if q_lower:
                judul_match = q_lower in (item.get("judul") or "").lower()
                bab_match = q_lower in (item.get("bab") or "").lower()
                matkul_match = q_lower in (item.get("matkul") or "").lower()
                if not (judul_match or bab_match or matkul_match):
                    continue
            if filters["tahun"] and item["display_year"] != filters["tahun"]:
                continue
            if filters["answer_key"] == "yes" and not item["has_answer_key"]:
                continue
            if filters["answer_key"] == "no" and item["has_answer_key"]:
                continue
            materials.append(item)

        if filters["sort"] == "title":
            materials.sort(key=lambda x: (x.get("judul") or "").lower())

    except Exception:
        current_app.logger.exception("Materials query failed")
        materials = []
        flash("Katalog belum dapat dimuat. Periksa koneksi Supabase.", "error")

    return render_template(
        "materials.html",
        materials=materials,
        filters=filters,
        available_years=available_years,
        categories=CATEGORIES,
        courses_by_semester=COURSES_BY_SEMESTER,
    )