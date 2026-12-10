from blueprints.localization import tr
from blueprints.course_choice import selected_course
import re
import uuid
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename
from blueprints.auth import login_required
from courses import AI_SPECIFIC, canonical_course, stored_names, COURSES_BY_SEMESTER, course_allowed, get_semester_by_matkul
from supabase_client import get_bucket_name, get_supabase_client, get_profile_client
from datetime import datetime, timedelta, timezone

materials_bp = Blueprint("materials", __name__)
ALLOWED_EXTENSIONS = {"pdf", "ppt", "pptx", "doc", "docx", "png", "jpg", "jpeg"}
CATEGORIES = ["Materi", "Quiz", "UTS", "UAS"]
QUESTION_TYPES = ["PG", "Essay"]


@materials_bp.app_template_global()
def ai_course_groups():
    english = request.cookies.get("ui_lang") == "en"
    label = "AI · Other required courses" if english else "KA · Mata kuliah wajib lainnya"
    return [(label, AI_SPECIFIC)]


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
    pg_keys = form.getlist("pg_key")
    essay_keys = form.getlist("essay_key")
    kunci_list = form.getlist("kunci_jawaban")
    tanya_list = form.getlist("pertanyaan")
    opsi_a_list = form.getlist("opsi_A")
    opsi_b_list = form.getlist("opsi_B")
    opsi_c_list = form.getlist("opsi_C")
    opsi_e_list = form.getlist("opsi_E")
    opsi_d_list = form.getlist("opsi_D")
    bahas_list = form.getlist("pembahasan")

    count = max(len(tanya_list), len(tipe_list), 1)
    drafts = []
    for i in range(count):
        tipe = tipe_list[i] if i < len(tipe_list) and tipe_list[i] in QUESTION_TYPES else "PG"
        keys = (pg_keys if tipe == "PG" else essay_keys) if pg_keys or essay_keys else kunci_list
        drafts.append({
            "tipe_soal": tipe,
            "kunci_jawaban": keys[i] if i < len(keys) else "",
            "pertanyaan": tanya_list[i] if i < len(tanya_list) else "",
            "opsi_A": opsi_a_list[i] if i < len(opsi_a_list) else "",
            "opsi_B": opsi_b_list[i] if i < len(opsi_b_list) else "",
            "opsi_C": opsi_c_list[i] if i < len(opsi_c_list) else "",
            "opsi_E": opsi_e_list[i] if i < len(opsi_e_list) else "",
            "opsi_D": opsi_d_list[i] if i < len(opsi_d_list) else "",
            "pembahasan": bahas_list[i] if i < len(bahas_list) else "",
        })
    if form.get("slot_editor"):
        selected = set(form.getlist("active_slot"))
        return [draft for index, draft in enumerate(drafts) if str(index) in selected]
    return drafts


def _render_upload(mode, selected_matkul, selected_jenis, selected_semester, form_data, questions_draft):
    return render_template(
        "upload.html",
        categories=CATEGORIES,
        question_types=QUESTION_TYPES,
        courses_by_semester=COURSES_BY_SEMESTER,
        selected_matkul=selected_matkul,
        selected_jenis=selected_jenis,
        selected_semester=selected_semester,
        mode=mode,
        form_data=form_data,
        questions_draft=questions_draft,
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
        selected_matkul = canonical_course(request.args.get("matkul", ""))
        selected_jenis = request.args.get("jenis", "Materi")
        selected_semester = get_semester_by_matkul(selected_matkul) if selected_matkul else ""
        mode = request.args.get("mode", "arsip")
        return _render_upload(
            mode=mode,
            selected_matkul=selected_matkul,
            selected_jenis=selected_jenis,
            selected_semester=selected_semester or "",
            form_data={},
            questions_draft=[_empty_question()],
        )

    mode = request.form.get("mode", "arsip")
    action = request.form.get("action", "save")
    title = request.form.get("judul", "").strip()
    matkul = selected_course(request.form)
    bab_raw = request.form.get("bab", "").strip()
    bab = bab_raw or None
    semester_raw = request.form.get("semester", "").strip()
    jenis = request.form.get("jenis", "Materi")
    file_obj = request.files.get("file")

    form_data = {
        "judul": title,
        "bab": bab_raw,
        "can_be_quiz": request.form.get("can_be_quiz") == "on",
    }
    questions_draft = _extract_questions_from_form(request.form) if mode == "soal" else [_empty_question()]

    # Tambah slot soal baru tanpa menyimpan ke database
    if mode == "soal" and action == "add_question":
        questions_draft.append(_empty_question())
        return _render_upload(mode, matkul, jenis, semester_raw, form_data, questions_draft)

    # Hapus slot soal tertentu tanpa menyimpan ke database
    if mode == "soal" and action.startswith("remove_"):
        idx_str = action.removeprefix("remove_")
        if idx_str.isdigit() and len(questions_draft) > 1:
            idx = int(idx_str)
            if 0 <= idx < len(questions_draft):
                questions_draft.pop(idx)
        return _render_upload(mode, matkul, jenis, semester_raw, form_data, questions_draft)

    # Validasi saat tombol Simpan & Unggah diklik
    if jenis not in CATEGORIES or not matkul or not title:
        flash("Judul, mata kuliah, dan kategori harus diisi.", "error")
        return _render_upload(mode, matkul, jenis, semester_raw, form_data, questions_draft)

    if not semester_raw.isdigit():
        semester = get_semester_by_matkul(matkul)
    else:
        semester = int(semester_raw)

    if not course_allowed(semester, matkul):
        flash("Mata kuliah tidak sesuai dengan semester yang dipilih.", "error")
        return _render_upload(mode, matkul, jenis, semester_raw, form_data, questions_draft)

    if mode == "arsip" and (not file_obj or not file_obj.filename):
        flash("Pilih file arsip yang akan diunggah.", "error")
        return _render_upload(mode, matkul, jenis, semester, form_data, questions_draft)

    valid_questions = []
    if mode == "soal":
        for q in questions_draft:
            pertanyaan = q["pertanyaan"].strip("\r\n")
            if not pertanyaan.strip():
                flash("Isi pertanyaan pada setiap soal yang dicentang.", "error")
                return _render_upload(mode, matkul, jenis, semester, form_data, questions_draft)
            tipe_soal = q["tipe_soal"]
            if tipe_soal not in QUESTION_TYPES:
                flash("Jenis soal tidak dikenal.", "error")
                return _render_upload(mode, matkul, jenis, semester, form_data, questions_draft)
            opsi = {
                letter: q[f"opsi_{letter}"].strip("\r\n")
                for letter in "ABCDE"
            }
            key = q["kunci_jawaban"].strip("\r\n")
            if tipe_soal == "PG" and key and (key not in opsi or not opsi[key].strip()):
                flash("Pilih kunci A–E yang opsi jawabannya telah diisi.", "error")
                return _render_upload(mode, matkul, jenis, semester, form_data, questions_draft)
            valid_questions.append({
                "matkul": matkul,
                "bab": bab,
                "tipe_soal": tipe_soal,
                "pertanyaan": pertanyaan,
                "opsi_pg": opsi if tipe_soal == "PG" else None,
                "kunci_jawaban": key if key.strip() else None,
                "pembahasan": q["pembahasan"].strip() or None,
            })

        if not valid_questions:
            flash("Minimal satu pertanyaan harus diisi.", "error")
            return _render_upload(mode, matkul, jenis, semester, form_data, questions_draft)

    try:
        client = get_supabase_client()
        stored = _store_file(file_obj, matkul) if file_obj and file_obj.filename else None
        file_path, file_url = stored if stored else (None, None)
        material_id = None
        can_be_quiz = form_data["can_be_quiz"] or mode == "soal"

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
            for row in valid_questions:
                row["material_id"] = material_id
            client.table("questions").insert(valid_questions).execute()
            flash((f"Questions uploaded: {len(valid_questions)}." if request.cookies.get("ui_lang") == "en" else f"{len(valid_questions)} soal berhasil diunggah."), "success")
        else:
            flash("Data berhasil diunggah.", "success")

        return redirect(url_for("materials.list_materials"))
    except ValueError as exc:
        flash(str(exc), "error")
    except Exception:
        current_app.logger.exception("Upload failed")
        flash("Upload gagal. Periksa koneksi Storage dan tabel Supabase.", "error")

    return _render_upload(mode, matkul, jenis, semester, form_data, questions_draft)


@materials_bp.app_template_filter("relative_upload")
def relative_upload(value, lang="id", now=None):
    if not value:
        return ""
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return ""
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    wib = timezone(timedelta(hours=7))
    days = (now.astimezone(wib).date() - stamp.astimezone(wib).date()).days
    seconds = max(0, int((now - stamp).total_seconds()))
    if days > 0:
        n, unit, english = days, "hari", "day"
    elif seconds >= 3600:
        n, unit, english = seconds // 3600, "jam", "hour"
    elif seconds >= 60:
        n, unit, english = seconds // 60, "menit", "minute"
    else:
        return "just now" if lang == "en" else "baru saja"
    if lang == "en":
        return f"{n} {english}{'s' if n != 1 else ''} ago"
    return f"{n} {unit} lalu"


@materials_bp.route("/materi")
@login_required
def list_materials():
    filters = {
        "q": request.args.get("q", "").strip(),
        "matkul": selected_course(request.args),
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
            query = query.in_("matkul", stored_names(filters["matkul"]))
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

        user_names = {}
        owners = sorted({item["uploaded_by"] for item in raw_materials if item.get("uploaded_by")})
        try:
            for offset in range(0, len(owners), 100):
                rows = (get_profile_client().table("users").select("id,nickname,nama")
                        .in_("id", owners[offset:offset + 100]).execute().data or [])
                for row in rows:
                    name = (row.get("nickname") or "").strip() or (row.get("nama") or "").strip()
                    if name:
                        user_names[row["id"]] = name
        except Exception:
            current_app.logger.warning("Archive uploader names unavailable")

        years_set = {str(y) for y in range(2022, 2027)}
        enriched = []
        for item in raw_materials:
            yr = _extract_year(item)
            if yr:
                years_set.add(yr)
            has_key = bool(item.get("can_be_quiz")) or (item.get("id") in ids_with_key)
            item["display_year"] = yr
            item["has_answer_key"] = has_key
            item["uploader_name"] = user_names.get(item.get("uploaded_by")) or (f"@{item['uploaded_by']}" if item.get("uploaded_by") else None)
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