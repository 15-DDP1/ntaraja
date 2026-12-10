from blueprints.localization import tr
from blueprints.course_choice import selected_course
from uuid import uuid4
from blueprints.quiz_drafts import draft_table, load_draft
from random import sample
import re
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER, stored_names, get_semester_by_matkul
from supabase_client import get_supabase_client, get_profile_client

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
        query = query.in_("matkul", stored_names(matkul))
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
    try:
        draft = load_draft()
    except Exception:
        draft = None
        flash("Draf belum dapat dimuat.", "error")
    if draft and request.args.get("mode") != "new":
        return render_template("quiz_choice.html", draft=draft)
    filters = {
        "matkul": selected_course(request.args),
        "kategori": request.args.get("kategori", "").strip(),
        "tahun": request.args.get("tahun", "").strip(),
        "semester": request.args.get("semester", "").strip(),
        "status_kunci": request.args.get("status_kunci", "all").strip() or "all",
        "jumlah": request.args.get("jumlah", ""),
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
        categories=CATEGORIES, draft=draft,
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
    matkul = selected_course(request.form)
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
        count = request.form.get("jumlah", "").strip()
        if count:
            if not count.isascii() or not count.isdigit() or len(count) > 9 or int(count) < 1:
                flash("Jumlah soal harus berupa bilangan bulat positif.", "error")
                return redirect(url_for("quiz.setup", **request.form.to_dict()))
            if int(count) > len(questions):
                flash((f"You requested {count} questions. Only {len(questions)} match these filters." if request.cookies.get("ui_lang") == "en" else f"Anda meminta {count} soal. Hanya {len(questions)} soal tersedia untuk filter ini."), "error")
                return redirect(url_for("quiz.setup", **request.form.to_dict()))
            questions = sample(questions, int(count))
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
        values = {
            "attempt_id": str(uuid4()), "question_ids": [q["id"] for q in questions],
            "matkul": matkul or "Semua Mata Kuliah",
            "deadline": (now + timedelta(seconds=seconds)).isoformat() if seconds else None,
            "answers": {}, "revision": 0,
        }
        previous = request.form.get("replace_attempt")
        if previous:
            updated = (draft_table().update(values).eq("user_id", session["user_id"])
                       .eq("attempt_id", previous).eq("revision", request.form.get("replace_revision", type=int))
                       .execute())
            if not updated.data:
                flash("Draf sudah berubah. Pilih kembali kuis yang ingin dimulai.", "error")
                return redirect(url_for("quiz.setup"))
        elif load_draft():
            flash("Ada kuis aktif. Pilih lanjutkan atau mulai kuis baru.", "info")
            return redirect(url_for("quiz.setup"))
        else:
            draft_table().insert(dict(values, user_id=session["user_id"])).execute()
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
    try:
        draft = load_draft()
        if not draft:
            return redirect(url_for("quiz.setup"))
        ids = draft["question_ids"]
        questions = get_supabase_client().table("questions").select("*").in_("id", ids).execute().data or []
        order = {value: index for index, value in enumerate(ids)}
        questions.sort(key=lambda item: order.get(item["id"], 9999))
    except Exception:
        current_app.logger.exception("Unable to load quiz questions")
        flash("Soal tidak dapat dimuat.", "error")
        return redirect(url_for("quiz.setup"))

    deadline = datetime.fromisoformat(draft["deadline"]) if draft["deadline"] else None
    deadline_label = deadline.astimezone().strftime("%H:%M") if deadline else None
    duration_seconds = None
    if deadline:
        duration_seconds = max(1, int((deadline - datetime.now(timezone.utc)).total_seconds()))
    return render_template(
        "quiz_play.html",
        questions=questions,
        matkul=draft["matkul"], draft=draft,
        deadline_label=deadline_label,
        duration_seconds=duration_seconds,
    )


@quiz_bp.route("/submit", methods=["POST"])
@login_required
def submit():
    try:
        draft = load_draft()
        if not draft or str(draft["attempt_id"]) != request.form.get("attempt_id"):
            flash("Kuis ini sudah ditutup.", "info")
            return redirect(url_for("home.index"))
        ids = draft["question_ids"]
        revision = request.form.get("revision", type=int)
        def current_revision(query):
            return (query.eq("user_id", session["user_id"])
                    .eq("attempt_id", draft["attempt_id"]).eq("revision", revision))

        if revision != draft["revision"]:
            flash("Draf berubah di perangkat lain. Buka versi terbaru.", "error")
            return redirect(url_for("quiz.play"))
        if request.form.get("action") == "save":
            answers = {str(i): request.form.get(f"jawaban_{i}", "") for i in ids}
            result = current_revision(draft_table().update({
                "answers": answers, "revision": revision + 1,
            })).execute()
            if not result.data:
                flash("Draf sudah berubah. Buka versi terbaru.", "error")
                return redirect(url_for("quiz.play"))
            flash("Draf kuis tersimpan.", "success")
            return redirect(url_for("home.index"))
        questions = get_supabase_client().table("questions").select("*").in_("id", ids).execute().data or []
    except Exception:
        current_app.logger.exception("Unable to retrieve answers")
        flash("Jawaban belum dapat dinilai.", "error")
        return redirect(url_for("quiz.setup"))

    order = {key: i for i, key in enumerate(ids)}
    if {q["id"] for q in questions} != set(ids):
        flash("Sebagian soal tidak dapat dimuat. Draf masih tersimpan.", "error")
        return redirect(url_for("quiz.setup"))
    questions.sort(key=lambda q: order[q["id"]])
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

    deadline = datetime.fromisoformat(draft["deadline"]) if draft["deadline"] else None
    is_late = bool(deadline and datetime.now(timezone.utc) > deadline)
    score = round(correct / graded * 100) if graded else None
    try:
        result = dict(results=answers, score=score, correct=correct, graded=graded, is_late=is_late)
        closed = get_profile_client().rpc("finish_quiz", {
            "p_user": session["user_id"], "p_attempt": draft["attempt_id"],
            "p_revision": revision, "p_result": result,
        }).execute()
        if not closed.data:
            flash("Kuis sudah berubah. Periksa versi terbaru.", "error")
            return redirect(url_for("home.index"))
    except Exception:
        current_app.logger.exception("Unable to close quiz draft")
        flash("Pengumpulan gagal. Periksa draf lalu coba kembali.", "error")
        return redirect(url_for("quiz.play"))
    return redirect(url_for("quiz.result", attempt=draft["attempt_id"]))


@quiz_bp.route("/result/<uuid:attempt>")
@login_required
def result(attempt):
    rows = (get_profile_client().table("quiz_completions").select("result")
            .eq("user_id", session["user_id"]).eq("attempt_id", str(attempt)).limit(1).execute().data)
    if not rows:
        from flask import abort
        abort(404)
    return render_template("quiz_result.html", **rows[0]["result"])
