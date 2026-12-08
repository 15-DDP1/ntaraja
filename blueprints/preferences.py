from flask import (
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
    "ui-gold": {"label": "UI Navy & Gold", "swatch": "#1e3a8a", "accent": "#d97706"},
    "emerald": {"label": "Emerald Scholar", "swatch": "#059669", "accent": "#0d9488"},
    "sunset": {"label": "Sunset Amber", "swatch": "#ea580c", "accent": "#db2777"},
    "mono": {"label": "Minimal Slate", "swatch": "#18181b", "accent": "#52525b"},
}

TEXTS = {
    "id": {
        "nav_main": "Menu Utama",
        "nav_account": "Akun & Preferensi",
        "nav_home": "Beranda",
        "nav_upload": "Upload Arsip",
        "nav_materials": "Lihat Materi",
        "nav_quiz": "Mainkan Quiz",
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
    },
    "en": {
        "nav_main": "Main Menu",
        "nav_account": "Account & Preferences",
        "nav_home": "Home",
        "nav_upload": "Upload Archive",
        "nav_materials": "Browse Materials",
        "nav_quiz": "Play Quiz",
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
    },
}

COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 hari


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

    brand_name = request.cookies.get("ui_brand_name", "ArsipKating").strip() or "ArsipKating"

    return {
        "ui": {
            "palette": palette,
            "theme": theme,
            "lang": lang,
            "radius": radius,
            "brand_name": brand_name,
            "palettes": PALETTES,
            "t": TEXTS[lang],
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
        clean_brand = data.get("brand_name", "").strip()[:28] or "ArsipKating"
        resp.set_cookie("ui_brand_name", clean_brand, max_age=COOKIE_MAX_AGE, samesite="Lax")

    if request.method == "POST":
        flash("Pengaturan tampilan berhasil diperbarui.", "success")

    return resp


@prefs_bp.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


@prefs_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = session["user_id"]
    programs = ["Reguler", "Kelas Internasional (KKI)", "Paralel", "Magister", "Doktor"]
    majors = ["Ilmu Komputer", "Sistem Informasi", "Teknologi Informasi", "Ilmu Komputasi"]
    years = [str(y) for y in range(2026, 2017, -1)]

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        program = request.form.get("program", "").strip()
        jurusan = request.form.get("jurusan", "").strip()
        angkatan_raw = request.form.get("angkatan", "").strip()

        if not nama:
            flash("Nama lengkap tidak boleh kosong.", "error")
            return redirect(url_for("prefs.profile"))

        session["display_name"] = nama
        session["program"] = program
        session["jurusan"] = jurusan
        session["angkatan"] = angkatan_raw

        try:
            from supabase_client import get_profile_client
            client = get_profile_client()
            payload = {
                "nama": nama,
                "jurusan": jurusan,
                "angkatan": int(angkatan_raw) if angkatan_raw.isdigit() else angkatan_raw,
            }
            if program:
                payload["program"] = program
            try:
                client.table("users").update(payload).eq("id", user_id).execute()
            except Exception:
                payload.pop("program", None)
                client.table("users").update(payload).eq("id", user_id).execute()
        except Exception:
            current_app.logger.debug("Supabase user update skipped or unavailable")

        flash("Perubahan profil berhasil disimpan.", "success")
        return redirect(url_for("prefs.profile"))

    user_profile = None
    uploads_count = 0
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

        mat_rows = (
            get_supabase_client()
            .table("materials")
            .select("id")
            .eq("uploaded_by", user_id)
            .execute()
            .data
            or []
        )
        uploads_count = len(mat_rows)
    except Exception:
        current_app.logger.debug("Profile lookup skipped or unavailable")

    quiz_history = session.get("quiz_history", [])
    quizzes_count = len(quiz_history)
    scored_quizzes = [q.get("score") for q in quiz_history if isinstance(q.get("score"), (int, float))]
    avg_score = round(sum(scored_quizzes) / len(scored_quizzes)) if scored_quizzes else 0

    profile_data = {
        "nama": (user_profile.get("nama") if user_profile else None)
                or session.get("display_name")
                or session.get("username")
                or "Mahasiswa",
        "username": session.get("username") or user_id,
        "program": (user_profile.get("program") if user_profile else None)
                   or session.get("program")
                   or "Reguler",
        "jurusan": (user_profile.get("jurusan") if user_profile else None)
                   or session.get("jurusan")
                   or "Ilmu Komputer",
        "angkatan": str((user_profile.get("angkatan") if user_profile else None)
                        or session.get("angkatan")
                        or "2026"),
    }

    return render_template(
        "profile.html",
        user_profile=user_profile,
        profile_data=profile_data,
        programs=programs,
        majors=majors,
        years=years,
        uploads_count=uploads_count,
        quizzes_count=quizzes_count,
        avg_score=avg_score,
    )


@prefs_bp.route("/history")
@login_required
def history():
    uploads = []
    try:
        from supabase_client import get_supabase_client
        uploads = (
            get_supabase_client()
            .table("materials")
            .select("*")
            .eq("uploaded_by", session["user_id"])
            .order("created_at", desc=True)
            .limit(20)
            .execute()
            .data
            or []
        )
    except Exception:
        current_app.logger.debug("History lookup skipped or unavailable")
    quiz_history = session.get("quiz_history", [])
    return render_template("history.html", uploads=uploads, quiz_history=quiz_history)