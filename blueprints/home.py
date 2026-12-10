from blueprints.localization import tr
from flask import flash
from blueprints.quiz_drafts import load_draft
import re
from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER
from supabase_client import get_supabase_client, get_profile_client

home_bp = Blueprint("home", __name__)


def _extract_year(item):
    judul = item.get("judul") or ""
    match = re.search(r"\b(20\d{2})\b", judul)
    if match:
        return match.group(1)
    created = str(item.get("created_at") or "")
    if len(created) >= 4 and created[:4].isdigit():
        return created[:4]
    return ""


@home_bp.route("/")
@login_required
def index():
    menu = request.args.get("menu", "")
    try:
        semester = int(request.args.get("semester", "")) if request.args.get("semester") else None
    except ValueError:
        semester = None
    courses = COURSES_BY_SEMESTER.get(semester, [])

    stats = {
        "total_materi": 0,
        "total_soal": 0,
        "quiz_selesai": 0,
        "upload_anda": 0,
    }
    recent_activities = []
    user_id = session.get("user_id")

    try:
        client = get_supabase_client()

        # Ambil data materi untuk statistik & aktivitas terbaru
        materials_res = client.table("materials").select("*").order("created_at", desc=True).execute()
        all_materials = materials_res.data or []
        stats["total_materi"] = len(all_materials)
        if user_id:
            stats["upload_anda"] = sum(1 for m in all_materials if m.get("uploaded_by") == user_id)

        # Ambil jumlah total bank soal
        questions_res = client.table("questions").select("id").execute()
        stats["total_soal"] = len(questions_res.data or [])

        # Ambil riwayat quiz pengguna (jika tabel tersedia)
        user_quizzes = []
        try:
            q_query = get_profile_client().table("quiz_completions").select("attempt_id,matkul,score,created_at", count="exact").order("created_at", desc=True)
            if user_id:
                q_query = q_query.eq("user_id", user_id)
            recent = q_query.limit(3).execute()
            user_quizzes = recent.data or []
            stats["quiz_selesai"] = recent.count or 0
        except Exception:
            pass

        # Gabungkan aktivitas terbaru (maksimal 3 kartu terbaru)
        combined = []
        for m in all_materials[:3]:
            yr = _extract_year(m)
            sub = f"{m.get('matkul', '')} · {yr}" if yr else (m.get("matkul") or "")
            combined.append({
                "type": "Arsip",
                "title": m.get("judul") or tr("Arsip Kuliah"),
                "subtitle": sub,
                "url": m.get("file_url") or url_for("materials.list_materials", matkul=m.get("matkul", "")),
                "is_external": bool(m.get("file_url")),
                "created_at": str(m.get("created_at") or ""),
            })

        for q in user_quizzes[:2]:
            matkul_label = q.get("matkul") or "Semua Matkul"
            kat_label = q.get("kategori") or "Semua Kategori"
            skor = q.get("score")
            combined.append({
                "type": "Quiz",
                "title": f"{tr(matkul_label)} · {tr(kat_label)}",
                "subtitle": (f"Score: {skor}%" if request.cookies.get("ui_lang") == "en" else f"Skor: {skor}%") if skor is not None else tr("Evaluasi mandiri"),
                "url": url_for("quiz.result", attempt=q["attempt_id"]),
                "is_external": False,
                "created_at": str(q.get("created_at") or ""),
            })

        combined.sort(key=lambda x: x["created_at"], reverse=True)
        recent_activities = combined[:3]
    except Exception:
        pass

    try:
        draft = load_draft()
    except Exception:
        draft = None
        flash("Draf kuis belum dapat dimuat.", "error")
    return render_template(
        "home.html", draft=draft,
        menu=menu,
        semester=semester,
        courses=courses,
        semesters=sorted(COURSES_BY_SEMESTER),
        courses_by_semester=COURSES_BY_SEMESTER,
        stats=stats,
        recent_activities=recent_activities,
    )


@home_bp.route("/go")
@login_required
def go():
    menu = request.args.get("menu")
    matkul = request.args.get("matkul", "").strip()
    if menu == "upload":
        if not matkul:
            abort(400, "Mata kuliah harus dipilih.")
        jenis = request.args.get("jenis", "Materi")
        return redirect(url_for("materials.upload", matkul=matkul, jenis=jenis))
    if menu == "materials":
        return redirect(url_for("materials.list_materials", matkul=matkul))
    if menu == "quiz":
        return redirect(url_for("quiz.setup", matkul=matkul))
    abort(400, "Menu tidak dikenal.")
