from flask import Blueprint, abort, redirect, render_template, request, url_for
from blueprints.auth import login_required
from courses import COURSES_BY_SEMESTER

home_bp = Blueprint("home", __name__)


@home_bp.route("/")
@login_required
def index():
    menu = request.args.get("menu", "")
    try:
        semester = int(request.args.get("semester", "")) if request.args.get("semester") else None
    except ValueError:
        semester = None
    courses = COURSES_BY_SEMESTER.get(semester, [])
    return render_template("home.html", menu=menu, semester=semester,
                           courses=courses, semesters=sorted(COURSES_BY_SEMESTER))


@home_bp.route("/go")
@login_required
def go():
    menu = request.args.get("menu")
    matkul = request.args.get("matkul", "").strip()
    if not matkul:
        abort(400, "Mata kuliah harus dipilih.")
    if menu == "upload":
        jenis = request.args.get("jenis", "Materi")
        return redirect(url_for("materials.upload", matkul=matkul, jenis=jenis))
    if menu == "materials":
        return redirect(url_for("materials.list_materials", matkul=matkul))
    if menu == "quiz":
        return redirect(url_for("quiz.setup", matkul=matkul))
    abort(400, "Menu tidak dikenal.")
