from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER
from supabase_client import supabase

quiz_bp = Blueprint("quiz", __name__)


@quiz_bp.route("/quiz", methods=["GET"])
@login_required
def setup():
    selected_matkul = request.args.get("matkul", "").strip()
    return render_template(
        "quiz_setup.html",
        courses_by_semester=COURSES_BY_SEMESTER,
        selected_matkul=selected_matkul,
    )


@quiz_bp.route("/quiz/start", methods=["POST"])
@login_required
def start():
    matkul = request.form.get("matkul", "").strip()
    bab = request.form.get("bab", "").strip()
    status_kunci = request.form.get("status_kunci", "all")
    durasi_raw = request.form.get("durasi_menit", "").strip()

    query = supabase.table("questions").select("*")
    if matkul:
        query = query.eq("matkul", matkul)
    if bab:
        query = query.ilike("bab", f"%{bab}%")

    try:
        rows = query.order("created_at", desc=True).execute().data or []
    except Exception as err:
        flash(f"Gagal memuat soal kuis: {err}", "error")
        return redirect(url_for("quiz.setup", matkul=matkul))

    # Filter status kunci jawaban di Python agar aman terhadap nilai NULL maupun string kosong
    filtered_questions = []
    for q in rows:
        has_key = bool(q.get("kunci_jawaban") and str(q.get("kunci_jawaban")).strip())
        if status_kunci == "ada" and not has_key:
            continue
        if status_kunci == "belum" and has_key:
            continue
        filtered_questions.append(q)

    if not filtered_questions:
        flash("Belum ada soal yang cocok dengan filter tersebut.", "error")
        return redirect(url_for("quiz.setup", matkul=matkul))

    durasi_menit = 0
    if durasi_raw:
        try:
            durasi_menit = int(durasi_raw)
            if durasi_menit < 0:
                durasi_menit = 0
        except ValueError:
            durasi_menit = 0

    deadline_str = None
    duration_sec = 0
    if durasi_menit > 0:
        now = datetime.now()
        deadline = now + timedelta(minutes=durasi_menit)
        session["quiz_deadline"] = deadline.isoformat()
        session["quiz_durasi_menit"] = durasi_menit
        deadline_str = deadline.strftime("%H:%M:%S WIB")
        duration_sec = durasi_menit * 60
    else:
        session.pop("quiz_deadline", None)
        session.pop("quiz_durasi_menit", None)

    session["quiz_question_ids"] = [q["id"] for q in filtered_questions]
    session["quiz_matkul"] = matkul or "Semua Mata Kuliah"

    return render_template(
        "quiz_play.html",
        questions=filtered_questions,
        matkul_label=session["quiz_matkul"],
        durasi_menit=durasi_menit,
        duration_sec=duration_sec,
        deadline_str=deadline_str,
    )


@quiz_bp.route("/quiz/submit", methods=["POST"])
@login_required
def submit():
    question_ids = session.get("quiz_question_ids")
    if not question_ids:
        flash("Sesi kuis tidak ditemukan. Silakan mulai kuis baru.", "error")
        return redirect(url_for("quiz.setup"))

    deadline_iso = session.get("quiz_deadline")
    durasi_menit = session.get("quiz_durasi_menit", 0)
    matkul_label = session.get("quiz_matkul", "Quiz")

    is_late = False
    submitted_at = datetime.now()
    deadline_str = None
    if deadline_iso:
        deadline_dt = datetime.fromisoformat(deadline_iso)
        deadline_str = deadline_dt.strftime("%H:%M:%S WIB")
        is_late = submitted_at > deadline_dt

    try:
        q_rows = supabase.table("questions").select("*").in_("id", question_ids).execute().data or []
    except Exception as err:
        flash(f"Gagal memeriksa jawaban: {err}", "error")
        return redirect(url_for("quiz.setup"))

    q_map = {str(q["id"]): q for q in q_rows}
    ordered_questions = [q_map[str(qid)] for qid in question_ids if str(qid) in q_map]

    # Ambil tautan file sumber asli jika soal terhubung ke tabel materials
    material_ids = list({q["material_id"] for q in ordered_questions if q.get("material_id")})
    material_map = {}
    if material_ids:
        try:
            m_rows = supabase.table("materials").select("id, judul, file_url").in_("id", material_ids).execute().data or []
            material_map = {str(m["id"]): m for m in m_rows}
        except Exception:
            pass

    results = []
    total_pg_berkunci = 0
    benar_pg = 0

    for q in ordered_questions:
        qid = str(q["id"])
        user_answer = request.form.get(f"jawaban_{qid}", "").strip()
        kunci = (q.get("kunci_jawaban") or "").strip()

        status = "tanpa_kunci"
        if q.get("tipe_soal") == "PG" and kunci:
            total_pg_berkunci += 1
            if user_answer.upper() == kunci.upper():
                benar_pg += 1
                status = "benar"
            else:
                status = "salah"
        elif q.get("tipe_soal") == "Essay" and kunci:
            status = "essay_berkunci"

        source_mat = material_map.get(str(q.get("material_id"))) if q.get("material_id") else None

        results.append({
            "question": q,
            "user_answer": user_answer,
            "kunci": kunci,
            "status": status,
            "source_file_url": source_mat["file_url"] if source_mat else None,
            "source_judul": source_mat["judul"] if source_mat else None,
        })

    skor_persen = round((benar_pg / total_pg_berkunci) * 100) if total_pg_berkunci > 0 else None

    # Bersihkan sesi kuis setelah selesai
    session.pop("quiz_question_ids", None)
    session.pop("quiz_deadline", None)
    session.pop("quiz_durasi_menit", None)
    session.pop("quiz_matkul", None)

    return render_template(
        "quiz_result.html",
        results=results,
        matkul_label=matkul_label,
        total_soal=len(results),
        total_pg_berkunci=total_pg_berkunci,
        benar_pg=benar_pg,
        skor_persen=skor_persen,
        durasi_menit=durasi_menit,
        deadline_str=deadline_str,
        submitted_str=submitted_at.strftime("%H:%M:%S WIB"),
        is_late=is_late,
    )