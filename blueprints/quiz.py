from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER
from supabase_client import get_supabase_client

quiz_bp = Blueprint("quiz", __name__, url_prefix="/quiz")


def _parse_deadline():
    value = session.get("quiz_deadline")
    if not value:
        return None
    return datetime.fromisoformat(value)


@quiz_bp.route("/")
@login_required
def setup():
    return render_template("quiz_setup.html", courses_by_semester=COURSES_BY_SEMESTER,
                           selected_matkul=request.args.get("matkul", ""))


@quiz_bp.route("/start", methods=["POST"])
@login_required
def start():
    matkul = request.form.get("matkul", "").strip()
    bab = request.form.get("bab", "").strip()
    status = request.form.get("status_kunci", "all")
    duration = request.form.get("durasi_menit", "").strip()
    if status not in {"all", "ada", "belum"}:
        status = "all"
    try:
        query = get_supabase_client().table("questions").select("*").eq("matkul", matkul)
        if bab: query = query.ilike("bab", f"%{bab}%")
        if status == "ada": query = query.not_.is_("kunci_jawaban", "null")
        if status == "belum": query = query.is_("kunci_jawaban", "null")
        questions = query.execute().data or []
        if not questions:
            flash("Belum ada soal yang sesuai dengan filter.", "error")
            return redirect(url_for("quiz.setup", matkul=matkul))
        seconds = None
        if duration:
            minutes = int(duration)
            if not 1 <= minutes <= 180: raise ValueError
            seconds = minutes * 60
        now = datetime.now(timezone.utc)
        session["quiz_question_ids"] = [q["id"] for q in questions]
        session["quiz_started_at"] = now.isoformat()
        session["quiz_deadline"] = (now + timedelta(seconds=seconds)).isoformat() if seconds else None
        session["quiz_matkul"] = matkul
        return redirect(url_for("quiz.play"))
    except ValueError:
        flash("Durasi harus berupa angka 1 sampai 180 menit.", "error")
    except Exception as e:
        print("ERROR QUIZ:", e)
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
        # Keep the selected order from the setup query.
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
    return render_template("quiz_play.html", questions=questions,
                           matkul=session.get("quiz_matkul", ""), deadline_label=deadline_label,
                           duration_seconds=duration_seconds)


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
    answers=[]; correct=0; graded=0
    for question in questions:
        user_answer=request.form.get(f"jawaban_{question['id']}", "").strip()
        key=(question.get("kunci_jawaban") or "").strip()
        is_correct=None
        if question.get("tipe_soal") == "PG" and key:
            graded += 1
            is_correct=user_answer.casefold() == key.casefold()
            if is_correct: correct += 1
        answers.append({"question":question,"user_answer":user_answer,"is_correct":is_correct})
    deadline=_parse_deadline()
    is_late=bool(deadline and datetime.now(timezone.utc) > deadline)
    score=round(correct/graded*100) if graded else None
    session.pop("quiz_question_ids",None)
    session.pop("quiz_started_at",None)
    session.pop("quiz_deadline",None)
    session.pop("quiz_matkul",None)
    return render_template("quiz_result.html", results=answers, score=score,
                           correct=correct, graded=graded, is_late=is_late)
