from blueprints.localization import tr
import secrets
from flask import (
    abort,
    Blueprint,
    current_app,
    flash,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from blueprints.auth import login_required

prefs_bp = Blueprint("prefs", __name__)

PALETTES = {
    "indigo": {"label": "Fasilkom Indigo", "swatch": "#4f46e5", "accent": "#0ea5e9"},
    "ui-gold": {"label": "Deep Blue & Teal", "swatch": "#203f79", "accent": "#08746d"},
    "emerald": {"label": "Emerald Scholar", "swatch": "#059669", "accent": "#0d9488"},
    "sunset": {"label": "Sunset Amber", "swatch": "#ea580c", "accent": "#db2777"},
    "mono": {"label": "Minimal Slate", "swatch": "#18181b", "accent": "#52525b"},
}

ACADEMIC_TRANSLATIONS = {
    "id": {
        "Reguler": "Reguler",
        "Regular": "Reguler",
        "Kelas Internasional (KKI)": "Kelas Internasional (KKI)",
        "International Class (KKI)": "Kelas Internasional (KKI)",
        "Paralel": "Paralel",
        "Parallel": "Paralel",
        "Magister": "Magister",
        "Master": "Magister",
        "Doktor": "Doktor",
        "Doctoral": "Doktor",
        "Ilmu Komputer": "Ilmu Komputer",
        "Computer Science": "Ilmu Komputer",
        "Sistem Informasi": "Sistem Informasi",
        "Information Systems": "Sistem Informasi",
        "Teknologi Informasi": "Teknologi Informasi",
        "Information Technology": "Teknologi Informasi",
        "Ilmu Komputasi": "Ilmu Komputasi",
        "Computational Science": "Ilmu Komputasi",
    },
    "en": {
        "Reguler": "Regular",
        "Regular": "Regular",
        "Kelas Internasional (KKI)": "International Class (KKI)",
        "International Class (KKI)": "International Class (KKI)",
        "Paralel": "Parallel",
        "Parallel": "Parallel",
        "Magister": "Master",
        "Master": "Master",
        "Doktor": "Doctoral",
        "Doctoral": "Doctoral",
        "Ilmu Komputer": "Computer Science",
        "Computer Science": "Computer Science",
        "Sistem Informasi": "Information Systems",
        "Information Systems": "Information Systems",
        "Teknologi Informasi": "Information Technology",
        "Information Technology": "Information Technology",
        "Ilmu Komputasi": "Computational Science",
        "Computational Science": "Computational Science",
    },
}

TEXTS = {
    "id": {
        "nav_main": "Menu Utama",
        "nav_account": "Akun & Preferensi",
        "nav_home": "Beranda",
        "nav_upload": "Upload Arsip",
        "nav_materials": "Lihat Materi",
        "nav_quiz": "Quiz",
        "nav_history": "Riwayat",
        "nav_profile": "Profil",
        "nav_settings": "Pengaturan",
        "nav_logout": "Keluar",
        "hero_badge": "Platform Arsip & Kuis Mahasiswa Fasilkom UI",
        "hero_title": "Semua arsip kating & latihan kuis dalam satu tempat.",
        "hero_desc": (
            "Akses catatan kuliah, arsip UTS/UAS, dan latihan kuis lintas angkatan "
            "lengkap dengan filter mata kuliah, bab, kategori, dan status kunci jawaban."
        ),
        "cta_sso": "Masuk dengan SSO UI",
        "login_card_title": "Masuk ke Akun SSO UI",
        "login_card_desc": (
            "Gunakan akun SSO UI Anda. Pengguna yang baru pertama kali masuk akan "
            "diminta melengkapi jurusan dan angkatan."
        ),
        "settings_title": "Pengaturan & Kustomisasi Developer",
        "settings_desc": (
            "Ubah palet warna, mode gelap/terang, bahasa antarmuka, gaya sudut UI, "
            "dan nama web sementara tanpa menyentuh kode CSS."
        ),
        "profile_title": "Profil Mahasiswa",
        "history_title": "Riwayat Aktivitas",
        "home_hello": "Halo",
        "home_subtitle": "Pilih fitur di bawah untuk mengunggah arsip, latihan kuis, atau menelusuri materi.",
        "home_cta_upload": "+ Upload Arsip & Soal",
        "stat_total_materials": "Total Materi",
        "stat_total_questions": "Total Bank Soal",
        "stat_quiz_done": "Quiz Selesai",
        "stat_your_uploads": "Upload Anda",
        "card_upload_title": "Upload Arsip & Soal",
        "card_upload_desc": "Unggah materi kuliah, soal Quiz, UTS, atau UAS lengkap dengan opsi answer key.",
        "card_upload_btn": "Lanjut Upload",
        "card_quiz_title": "Quiz",
        "card_quiz_desc": "Kustomisasi latihan berdasarkan matkul, tahun, semester, kunci jawaban, dan timer.",
        "card_quiz_btn": "Atur & Mulai Quiz",
        "card_mat_title": "Lihat Materi",
        "card_mat_desc": "Jelajahi katalog arsip kating dengan pencarian cepat dan filter multi-kriteria.",
        "card_mat_btn": "Buka Katalog Materi",
        "all_courses": "Semua Mata Kuliah",
        "recent_title": "Aktivitas Terbaru",
        "recent_all": "Lihat Semua History",
        "recent_empty": "Belum ada aktivitas terbaru. Mulai unggah arsip atau kerjakan latihan kuis!",
        "mat_title": "Katalog Arsip & Materi",
        "mat_subtitle": "Cari rangkuman, soal quiz, UTS, dan UAS berdasarkan mata kuliah, tahun, atau semester.",
        "mat_search_ph": "Cari judul atau bab...",
        "all_categories": "Semua Kategori",
        "all_years": "Semua Tahun",
        "all_semesters": "Semua Semester",
        "status_key_all": "Status Answer Key: Semua",
        "status_key_yes": "Ada Answer Key / Quiz",
        "status_key_no": "Tanpa Answer Key",
        "sort_newest": "Urutkan: Terbaru",
        "sort_oldest": "Urutkan: Terlama",
        "sort_title": "Urutkan: Judul (A–Z)",
        "btn_apply": "Terapkan",
        "btn_reset": "Reset",
        "archive_unit": "arsip",
        "badge_has_key": "Ada Answer Key",
        "btn_preview": "Detail / Pratinjau",
        "bank_note": "Soal Bank",
        "empty_mat_title": "Belum ada arsip yang sesuai",
        "empty_mat_desc": "Coba ubah filter pencarianmu atau unggah arsip baru untuk mata kuliah ini.",
        "btn_upload_archive": "Upload Arsip",
        "up_title": "Upload Arsip & Soal",
        "up_subtitle": "Unggah rangkuman, arsip ujian, atau tambahkan soal ke bank soal.",
        "btn_back_catalog": "← Kembali ke Katalog",
        "tab_file": "File Arsip",
        "tab_bank": "Bank Soal",
        "lbl_title": "Judul Arsip / Sumber Soal",
        "ph_title": "Contoh: Rangkuman UTS DDP 1 2025: Rekursi & List",
        "lbl_category": "Kategori",
        "lbl_semester": "Semester",
        "opt_choose_sem": "Pilih semester",
        "lbl_course": "Mata kuliah",
        "opt_choose_course": "Pilih mata kuliah",
        "lbl_chapter": "Bab (opsional)",
        "ph_chapter": "Contoh: Rekursi, Graph & BST",
        "lbl_file_source": "File sumber (PDF, PPT, DOC, atau gambar)",
        "file_hint": "Batas berkas: 16 MB. Validasi dilakukan oleh Flask.",
        "chk_can_quiz": "Arsip ini dilengkapi kunci jawaban / bisa dijadikan bahan kuis",
        "lbl_q_type": "Jenis soal",
        "opt_pg": "PG (Pilihan Ganda)",
        "opt_essay": "Essay (Uraian)",
        "lbl_ans_key": "Kunci jawaban (opsional)",
        "ph_ans_key": "Contoh: A (untuk PG) atau jawaban singkat",
        "lbl_question": "Pertanyaan",
        "ph_question": "Tulis pertanyaan soal di sini...",
        "pg_note": "Isi Opsi A–E di bawah ini jika memilih jenis soal PG (kosongkan jika memilih Essay):",
        "lbl_opt": "Opsi",
        "lbl_explanation": "Pembahasan (opsional)",
        "ph_explanation": "Tulis penjelasan atau langkah jawaban...",
        "btn_save_upload": "Simpan & Unggah",
        "btn_cancel": "Batal",
        "qz_title": "Kustomisasi Quiz",
        "qz_subtitle": "Kosongkan / biarkan \"Semua\" untuk menyertakan seluruh pilihan.",
        "qz_status_all": "Semua (Ada & Belum Ada)",
        "qz_status_yes": "Ada Answer Key",
        "qz_status_no": "Belum Ada Answer Key",
        "qz_timer_label": "Opsi Timer (Pilih / Custom Menit)",
        "qz_no_timer": "Tanpa Timer",
        "qz_minutes": "Menit",
        "qz_custom_ph": "Custom (mnt)",
        "qz_match_eyebrow": "SOAL COCOK",
        "qz_found": "soal ditemukan",
        "qz_check_btn": "Cek Soal Cocok",
        "qz_start_btn": "Mulai Quiz",
        "prof_card_title": "Profil",
        "prof_fullname": "Nama Lengkap",
        "prof_program": "Program",
        "prof_major": "Jurusan",
        "prof_batch": "Angkatan",
        "prof_uploads": "Uploads",
        "prof_quizzes": "Quizzes",
        "prof_avg": "Avg Score",
        "hist_subtitle": "Riwayat arsip yang Anda unggah serta latihan kuis terbaru.",
        "hist_uploads_title": "Arsip yang Pernah Diunggah",
        "hist_open_file": "Buka File",
        "hist_no_uploads": "Belum ada riwayat unggahan yang ditemukan untuk akun ini.",
        "hist_quiz_title": "Riwayat Quiz Terakhir",
        "hist_no_quiz": "Belum ada riwayat kuis pada sesi ini.",
    },
    "en": {
        "nav_main": "Main Menu",
        "nav_account": "Account & Preferences",
        "nav_home": "Home",
        "nav_upload": "Upload Archive",
        "nav_materials": "Browse Materials",
        "nav_quiz": "Quiz",
        "nav_history": "History",
        "nav_profile": "Profile",
        "nav_settings": "Settings",
        "nav_logout": "Sign Out",
        "hero_badge": "Fasilkom UI Student Archive & Quiz Platform",
        "hero_title": "Every senior's archive & practice quiz in one workspace.",
        "hero_desc": (
            "Access lecture notes, midterm/final archives, and practice quizzes "
            "filtered by course, chapter, category, and answer key availability."
        ),
        "cta_sso": "Log in with SSO UI",
        "login_card_title": "Sign in with SSO UI",
        "login_card_desc": (
            "Use your SSO UI account. First-time users will be asked to complete "
            "their major and batch year."
        ),
        "settings_title": "Settings & Developer Customization",
        "settings_desc": (
            "Switch color palettes, light/dark mode, language, corner radius, "
            "and test temporary brand names without editing CSS."
        ),
        "profile_title": "Student Profile",
        "history_title": "Activity History",
        "home_hello": "Hello",
        "home_subtitle": "Choose a feature below to upload archives, practice quizzes, or browse study materials.",
        "home_cta_upload": "+ Upload Archive & Quiz",
        "stat_total_materials": "Total Materials",
        "stat_total_questions": "Question Bank",
        "stat_quiz_done": "Quizzes Completed",
        "stat_your_uploads": "Your Uploads",
        "card_upload_title": "Upload Archive & Questions",
        "card_upload_desc": "Share lecture notes, Quiz, Midterm, or Final archives with optional answer keys.",
        "card_upload_btn": "Continue Upload",
        "card_quiz_title": "Quiz",
        "card_quiz_desc": "Customize practice sessions by course, year, semester, answer key, and timer.",
        "card_quiz_btn": "Setup & Start Quiz",
        "card_mat_title": "Browse Materials",
        "card_mat_desc": "Explore senior archives with fast keyword search and multi-criteria filters.",
        "card_mat_btn": "Open Material Catalog",
        "all_courses": "All Courses",
        "recent_title": "Recent Activity",
        "recent_all": "View All History",
        "recent_empty": "No recent activity yet. Start uploading archives or practicing quizzes!",
        "mat_title": "Archive & Material Catalog",
        "mat_subtitle": "Search summaries, quiz questions, midterms, and finals by course, year, or semester.",
        "mat_search_ph": "Search title or chapter...",
        "all_categories": "All Categories",
        "all_years": "All Years",
        "all_semesters": "All Semesters",
        "status_key_all": "Answer Key Status: All",
        "status_key_yes": "Has Answer Key / Quiz",
        "status_key_no": "No Answer Key",
        "sort_newest": "Sort: Newest",
        "sort_oldest": "Sort: Oldest",
        "sort_title": "Sort: Title (A–Z)",
        "btn_apply": "Apply",
        "btn_reset": "Reset",
        "archive_unit": "archives",
        "badge_has_key": "Has Answer Key",
        "btn_preview": "Details / Preview",
        "bank_note": "Question Bank",
        "empty_mat_title": "No matching archives found",
        "empty_mat_desc": "Try adjusting your search filters or upload a new archive for this course.",
        "btn_upload_archive": "Upload Archive",
        "up_title": "Upload Archive & Questions",
        "up_subtitle": "Upload study summaries, exam archives, or add questions to the question bank.",
        "btn_back_catalog": "← Back to Catalog",
        "tab_file": "Archive File",
        "tab_bank": "Question Bank",
        "lbl_title": "Archive Title / Question Source",
        "ph_title": "Example: DDP 1 Midterm Summary 2025: Recursion & Lists",
        "lbl_category": "Category",
        "lbl_semester": "Semester",
        "opt_choose_sem": "Select semester",
        "lbl_course": "Course",
        "opt_choose_course": "Select course",
        "lbl_chapter": "Chapter (optional)",
        "ph_chapter": "Example: Recursion, Graph & BST",
        "lbl_file_source": "Source file (PDF, PPT, DOC, or image)",
        "file_hint": "Max file size: 16 MB. Validated by Flask server.",
        "chk_can_quiz": "This archive includes an answer key / can be used for quizzes",
        "lbl_q_type": "Question type",
        "opt_pg": "MCQ (Multiple Choice)",
        "opt_essay": "Essay",
        "lbl_ans_key": "Answer key (optional)",
        "ph_ans_key": "Example: A (for MCQ) or short answer",
        "lbl_question": "Question",
        "ph_question": "Write the question text here...",
        "pg_note": "Fill in Options A–E below if you selected MCQ (leave blank for Essay):",
        "lbl_opt": "Option",
        "lbl_explanation": "Explanation (optional)",
        "ph_explanation": "Write the solution steps or explanation...",
        "btn_save_upload": "Save & Upload",
        "btn_cancel": "Cancel",
        "qz_title": "Quiz Customization",
        "qz_subtitle": "Leave as \"All\" to include every available option.",
        "qz_status_all": "All (With & Without Key)",
        "qz_status_yes": "Has Answer Key",
        "qz_status_no": "No Answer Key",
        "qz_timer_label": "Timer Option (Select / Custom Mins)",
        "qz_no_timer": "No Timer",
        "qz_minutes": "Minutes",
        "qz_custom_ph": "Custom (min)",
        "qz_match_eyebrow": "MATCHING QUESTIONS",
        "qz_found": "questions found",
        "qz_check_btn": "Check Matching",
        "qz_start_btn": "Start Quiz",
        "prof_card_title": "Profile",
        "prof_fullname": "Full Name",
        "prof_program": "Program",
        "prof_major": "Major",
        "prof_batch": "Batch Year",
        "prof_uploads": "Uploads",
        "prof_quizzes": "Quizzes",
        "prof_avg": "Avg Score",
        "hist_subtitle": "History of archives you have uploaded and your recent quiz sessions.",
        "hist_uploads_title": "Uploaded Archives",
        "hist_open_file": "Open File",
        "hist_no_uploads": "No upload history found for this account yet.",
        "hist_quiz_title": "Recent Quiz History",
        "hist_no_quiz": "No quiz history in this session yet.",
    },
}

COOKIE_MAX_AGE = 60 * 60 * 24 * 30


@prefs_bp.app_context_processor
def inject_ui_preferences():
    palette = request.cookies.get("ui_palette", "indigo")
    if palette not in PALETTES:
        palette = "indigo"

    theme = request.cookies.get("ui_theme", "light")
    if theme not in ("light", "dark"):
        theme = "light"

    lang = request.cookies.get("ui_lang", "id")
    if lang not in ("id", "en"):
        lang = "id"

    radius = request.cookies.get("ui_radius", "rounded")
    if radius not in ("rounded", "sharp"):
        radius = "rounded"

    brand_name = request.cookies.get("ui_brand_name", "ArsipAnda").strip() or "ArsipAnda"
    if brand_name == "ArsipKating":
        brand_name = "ArsipAnda"

    return {
        "tr": tr,
        "ui": {
            "palette": palette,
            "theme": theme,
            "lang": lang,
            "radius": radius,
            "brand_name": brand_name,
            "palettes": PALETTES,
            "t": TEXTS[lang],
            "acad": ACADEMIC_TRANSLATIONS[lang],
        }
    }


@prefs_bp.route("/set-pref", methods=["GET", "POST"])
def set_pref():
    data = request.form if request.method == "POST" else request.args
    next_url = request.referrer or url_for("home.index" if session.get("user_id") else "auth.login")
    resp = make_response(redirect(next_url))

    if data.get("palette") in PALETTES:
        resp.set_cookie("ui_palette", data["palette"], max_age=COOKIE_MAX_AGE, samesite="Lax")
    if data.get("theme") in ("light", "dark"):
        resp.set_cookie("ui_theme", data["theme"], max_age=COOKIE_MAX_AGE, samesite="Lax")
    if data.get("lang") in ("id", "en"):
        resp.set_cookie("ui_lang", data["lang"], max_age=COOKIE_MAX_AGE, samesite="Lax")
    if data.get("radius") in ("rounded", "sharp"):
        resp.set_cookie("ui_radius", data["radius"], max_age=COOKIE_MAX_AGE, samesite="Lax")
    if "brand_name" in data:
        clean_brand = data.get("brand_name", "").strip()[:28] or "ArsipAnda"
        resp.set_cookie("ui_brand_name", clean_brand, max_age=COOKIE_MAX_AGE, samesite="Lax")

    if request.method == "POST":
        flash("Pengaturan tampilan berhasil diperbarui.", "success")

    return resp


@prefs_bp.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


def _quiz_metrics(client, user_id):
    total = graded = points = 0
    cursor = None
    while True:
        query = client.table("quiz_completions").select("attempt_id,score").eq("user_id", user_id)
        if cursor:
            query = query.gt("attempt_id", cursor)
        rows = query.order("attempt_id").limit(500).execute().data or []
        if not rows:
            break
        total += len(rows)
        scores = [row["score"] for row in rows if row["score"] is not None]
        graded += len(scores)
        points += sum(scores)
        cursor = rows[-1]["attempt_id"]
    return total, round(points / graded) if graded else None


@prefs_bp.app_template_filter("action_date")
def action_date(value, lang="id"):
    from datetime import datetime, timedelta, timezone
    if not value:
        return "—"
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return "—"
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    local = stamp.astimezone(timezone(timedelta(hours=7)))
    months = ("Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember"
              if lang != "en" else "January February March April May June July August September October November December")
    return f"{local.day} {months.split()[local.month - 1]} {local.year}"


@prefs_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = session["user_id"]
    if request.method == "POST":
        token = session.get("logout_token")
        if not token or not secrets.compare_digest(token, request.form.get("token", "")):
            abort(400)
        nickname = request.form.get("nickname", "").strip()
        if "nickname" not in request.form or len(nickname) > 40:
            flash("Nama panggilan maksimal 40 karakter.", "error")
        else:
            from supabase_client import get_profile_client
            try:
                saved = (get_profile_client().table("users")
                         .update({"nickname": nickname or None})
                         .eq("id", user_id).execute())
                if not saved.data:
                    raise ValueError("Profile missing")
                flash("Profil berhasil disimpan.", "success")
            except Exception:
                current_app.logger.exception("Profile update failed")
                flash("Profil belum tersimpan. Periksa konfigurasi Supabase.", "error")
        return redirect(url_for("prefs.profile"))
    user_profile = None
    uploads_count = None
    try:
        from supabase_client import get_profile_client, get_supabase_client

        rows = (
            get_profile_client()
            .table("users")
            .select("*")
            .eq("id", user_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if rows:
            user_profile = rows[0]

    except Exception:
        current_app.logger.exception("Profile lookup failed")
    try:
        uploads_count = (get_profile_client().table("materials").select("id", count="exact")
                         .eq("uploaded_by", user_id).limit(1).execute().count)
    except Exception:
        current_app.logger.exception("Upload count failed")
        flash("Could not load your upload count." if request.cookies.get("ui_lang") == "en" else "Jumlah unggahan belum dapat dimuat.", "error")

    quizzes_count = avg_score = None
    try:
        quizzes_count, avg_score = _quiz_metrics(get_profile_client(), user_id)
    except Exception:
        current_app.logger.exception("Unable to load profile quiz metrics")
        flash("Statistik kuis belum dapat dimuat.", "error")

    lang = request.cookies.get("ui_lang", "id")
    if lang not in ("id", "en"):
        lang = "id"
    acad_map = ACADEMIC_TRANSLATIONS[lang]

    raw_program = (user_profile.get("program") if user_profile else None) or session.get("program") or "Reguler"
    raw_jurusan = (user_profile.get("jurusan") if user_profile else None) or session.get("jurusan") or "Ilmu Komputer"

    profile_data = {
        "nama": (user_profile.get("nama") if user_profile else None)
        or session.get("display_name")
        or session.get("username")
        or "Mahasiswa",
        "username": session.get("username") or user_id,
        "program": acad_map.get(raw_program, raw_program),
        "jurusan": acad_map.get(raw_jurusan, raw_jurusan),
        "angkatan": str(
            (user_profile.get("angkatan") if user_profile else None)
            or session.get("angkatan")
            or "2026"
        ),
    }

    return render_template(
        "profile.html",
        user_profile=user_profile,
        profile_data=profile_data,
        uploads_count=uploads_count,
        quizzes_count=quizzes_count,
        avg_score=avg_score,
    )


@prefs_bp.route("/history")
@login_required
def history():
    from supabase_client import get_profile_client, get_supabase_client
    from flask import abort

    view = request.args.get("tab", "ringkas")
    if view not in {"ringkas", "arsip", "kuis"}:
        abort(404)
    page = max(1, request.args.get("page", 1, type=int))
    limit = 7 if view == "ringkas" else 25
    offset = 0 if view == "ringkas" else (page - 1) * limit
    entries = {}
    more = {}
    for kind in ("arsip", "kuis"):
        if view not in ("ringkas", kind):
            continue
        try:
            if kind == "arsip":
                query = get_profile_client().table("materials").select("id,judul,matkul,kategori,file_url,created_at").eq("uploaded_by", session["user_id"])
                tie = "id"
            else:
                query = (get_profile_client().table("quiz_completions")
                         .select("attempt_id,matkul,score,created_at").eq("user_id", session["user_id"]))
                tie = "attempt_id"
            rows = query.order("created_at", desc=True).order(tie, desc=True).range(offset, offset + limit).execute().data or []
        except Exception:
            current_app.logger.exception("History query failed")
            flash((("Could not load archive history." if kind == "arsip" else "Could not load quiz history.") if request.cookies.get("ui_lang") == "en" else f"Riwayat {kind} belum dapat dimuat."), "error")
            rows = []
        entries[kind] = rows[:limit]
        more[kind] = len(rows) > limit
    return render_template("history.html", entries=entries, more=more, view=view, page=page)
