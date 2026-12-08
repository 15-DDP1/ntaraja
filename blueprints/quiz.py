import re
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER, get_semester_by_matkul
from supabase_client import get_supabase_client

quiz_bp = Blueprint("quiz", __name__, url_prefix="/quiz")
CATEGORIES = ["Materi", "Quiz", "UTS", "UAS"]
TIMER_OPTIONS = [
    ("", "Tanpa Timer"),
    ("5", "5 Menit"),
    ("10", "10 Menit"),
    ("15", "15 Menit"),
    ("30", "30 Menit"),
    ("60", "60 Menit"),
]


def _parse_deadline():
    value = session.get("quiz_deadline")
    if not value:
        return None
    return datetime.fromisoformat(value)


def _extract_year(item):
    judul = item.get("judul") or ""
    match = re.search(r"\b(20\d{2})\b", judul)
    if match:
        return match.group(1)
    created = str(item.get("created_at") or "")
    if len(created) >= 4 and created[:4].isdigit():
        return created[:4]
    return ""


def _filter_questions(matkul="", kategori="", tahun="", semester="", status="all"):
    client = get_supabase_client()
    query = client.table("questions").select("*")
    if matkul:
        query = query.eq("matkul", matkul)
    if status == "ada":
        query = query.not_.is_("kunci_jawaban", "null")
    elif status == "belum":
        query = query.is_("kunci_jawaban", "null")

    questions = query.execute().data or []

    # Ambil metadata material (kategori, tahun, semester) jika terhubung lewat material_id
    materials_map = {}
    try:
        m_rows = client.table("materials").select("id, kategori, semester, judul, created_at").execute().data or []
        for m in m_rows:
            materials_map[m["id"]] = m
    except Exception:
        pass

    filtered = []
    for q in questions:
        mat = materials_map.get(q.get("material_id"), {})
        q_kategori = q.get("kategori") or mat.get("kategori") or "Quiz"
        q_semester = q.get("semester") or mat.get("semester") or get_semester_by_matkul(q.get("matkul", ""))
        q_tahun = _extract_year(mat) or _extract_year(q)

        # Pastikan string kosong di kunci_jawaban dianggap belum ada kunci
        has_key = bool((q.get("kunci_jawaban") or "").strip())
        if status == "ada" and not has_key:
            continue
        if status == "belum" and has_key:
            continue

        if kategori and q_kategori != kategori:
            continue
        if semester.isdigit() and str(q_semester) != semester:
            continue
        if tahun and q_tahun != tahun:
            continue

        filtered.append(q)

    return filtered


@quiz_bp.route("/")
@login_required
def setup():
    filters = {
        "matkul": request.args.get("matkul", "").strip(),
        "kategori": request.args.get("kategori", "").strip(),
        "tahun": request.args.get("tahun", "").strip(),
        "semester": request.args.get("semester", "").strip(),
        "status_kunci": request.args.get("status_kunci", "all").strip() or "all",
        "durasi_menit": request.args.get("durasi_menit", "").strip(),
    }
    if filters["status_kunci"] not in {"all", "ada", "belum"}:
        filters["status_kunci"] = "all"

    years = [str(y) for y in range(2026, 2021, -1)]
    matched_questions = []
    try:
        matched_questions = _filter_questions(
            matkul=filters["matkul"],
            kategori=filters["kategori"],
            tahun=filters["tahun"],
            semester=filters["semester"],
            status=filters["status_kunci"],
        )
    except Exception:
        current_app.logger.exception("Quiz preview query failed")

    pg_count = sum(1 for q in matched_questions if q.get("tipe_soal") == "PG")
    essay_count = sum(1 for q in matched_questions if q.get("tipe_soal") == "Essay")

    return render_template(
        "quiz_setup.html",
        courses_by_semester=COURSES_BY_SEMESTER,
        categories=CATEGORIES,
        years=years,
        timer_options=TIMER_OPTIONS,
        filters=filters,
        total_matched=len(matched_questions),
        pg_count=pg_count,
        essay_count=essay_count,
    )


@quiz_bp.route("/start", methods=["POST"])
@login_required
def start():
    matkul = request.form.get("matkul", "").strip()
    kategori = request.form.get("kategori", "").strip()
    tahun = request.form.get("tahun", "").strip()
    semester = request.form.get("semester", "").strip()
    status = request.form.get("status_kunci", "all").strip()
    duration = request.form.get("durasi_menit", "").strip()

    if status not in {"all", "ada", "belum"}:
        status = "all"

    try:
        questions = _filter_questions(
            matkul=matkul,
            kategori=kategori,
            tahun=tahun,
            semester=semester,
            status=status,
        )
        if not questions:
            flash("Belum ada soal yang sesuai dengan filter.", "error")
            return redirect(url_for(
                "quiz.setup",
                matkul=matkul,
                kategori=kategori,
                tahun=tahun,
                semester=semester,
                status_kunci=status,
                durasi_menit=duration,
            ))

        seconds = None
        if duration:
            minutes = int(duration)
            if not 1 <= minutes <= 180:
                raise ValueError
            seconds = minutes * 60

        now = datetime.now(timezone.utc)
        session["quiz_question_ids"] = [q["id"] for q in questions]
        session["quiz_started_at"] = now.isoformat()
        session["quiz_deadline"] = (now + timedelta(seconds=seconds)).isoformat() if seconds else None
        session["quiz_matkul"] = matkul or "Semua Mata Kuliah"
        return redirect(url_for("quiz.play"))
    except ValueError:
        flash("Durasi harus berupa angka 1 sampai 180 menit.", "error")
    except Exception:
        current_app.logger.exception("Quiz setup failed")
        flash("Kuis belum dapat dimulai. Periksa tabel questions di Supabase.", "error")

    return redirect(url_for("quiz.setup", matkul=matkul))


@quiz_bp.route("/play")
@login_required
def play():
    ids = session.get("quiz_question_ids", [])
    if not ids:
        return redirect(url_for("quiz.setup"))
    try:
        questions = get_supabase_client().table("questions").select("*").in_("id", ids).execute().data or []
        order = {value: index for index, value in enumerate(ids)}
        questions.sort(key=lambda item: order.get(item["id"], 9999))
    except Exception:
        current_app.logger.exception("Unable to load quiz questions")
        flash("Soal tidak dapat dimuat.", "error")
        return redirect(url_for("quiz.setup"))

    deadline = _parse_deadline()
    deadline_label = deadline.astimezone().strftime("%H:%M") if deadline else None
    duration_seconds = None
    started = session.get("quiz_started_at")
    if deadline and started:
        duration_seconds = max(1, int((deadline - datetime.fromisoformat(started)).total_seconds()))
    return render_template(
        "quiz_play.html",
        questions=questions,
        matkul=session.get("quiz_matkul", ""),
        deadline_label=deadline_label,
        duration_seconds=duration_seconds,
    )


@quiz_bp.route("/submit", methods=["POST"])
@login_required
def submit():
    ids = session.get("quiz_question_ids", [])
    if not ids:
        flash("Sesi kuis tidak ditemukan. Silakan mulai lagi.", "error")
        return redirect(url_for("quiz.setup"))
    try:
        questions = get_supabase_client().table("questions").select("*").in_("id", ids).execute().data or []
    except Exception:
        current_app.logger.exception("Unable to retrieve answers")
        flash("Jawaban belum dapat dinilai.", "error")
        return redirect(url_for("quiz.setup"))

    answers = []
    correct = 0
    graded = 0
    for question in questions:
        user_answer = request.form.get(f"jawaban_{question['id']}", "").strip()
        key = (question.get("kunci_jawaban") or "").strip()
        is_correct = None
        if question.get("tipe_soal") == "PG" and key:
            graded += 1
            is_correct = user_answer.casefold() == key.casefold()
            if is_correct:
                correct += 1
        answers.append({"question": question, "user_answer": user_answer, "is_correct": is_correct})

    deadline = _parse_deadline()
    is_late = bool(deadline and datetime.now(timezone.utc) > deadline)
    score = round(correct / graded * 100) if graded else None
    session.pop("quiz_question_ids", None)
    session.pop("quiz_started_at", None)
    session.pop("quiz_deadline", None)
    session.pop("quiz_matkul", None)
    return render_template(
        "quiz_result.html",
        results=answers,
        score=score,
        correct=correct,
        graded=graded,
        is_late=is_late,
    )
