import os
import xml.etree.ElementTree as ET
from functools import wraps
from urllib.parse import urljoin
import requests
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from supabase_client import get_supabase_client

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def _profile_exists(user_id):
    client = get_supabase_client()
    rows = client.table("users").select("id").eq("id", user_id).limit(1).execute().data or []
    return bool(rows)


@auth_bp.route("/login")
def login():
    if os.getenv("DEMO_AUTH", "true").lower() == "true":
        session["user_id"] = "demo-user"
        session["username"] = "demo-user"
        session["display_name"] = "Mahasiswa Demo"
        return redirect(url_for("home.index"))
    cas_server = os.getenv("CAS_SERVER", "https://sso.ui.ac.id/cas2").rstrip("/")
    service = os.getenv("CAS_SERVICE_URL") or url_for("auth.callback", _external=True)
    return redirect(f"{cas_server}/login?service={requests.utils.quote(service, safe='')}")


@auth_bp.route("/callback")
def callback():
    ticket = request.args.get("ticket")
    if not ticket:
        flash("Tiket SSO tidak ditemukan. Silakan masuk kembali.", "error")
        return redirect(url_for("auth.login"))
    cas_server = os.getenv("CAS_SERVER", "https://sso.ui.ac.id/cas2").rstrip("/")
    service = os.getenv("CAS_SERVICE_URL") or url_for("auth.callback", _external=True)
    try:
        response = requests.get(
            f"{cas_server}/serviceValidate",
            params={"ticket": ticket, "service": service}, timeout=10,
        )
        response.raise_for_status()
        root = ET.fromstring(response.text)
        user_node = next((node for node in root.iter() if node.tag.endswith("}user") or node.tag == "user"), None)
        if user_node is None or not (user_node.text or "").strip():
            raise ValueError("CAS tidak mengembalikan identitas pengguna.")
        username = user_node.text.strip()
    except (requests.RequestException, ET.ParseError, ValueError) as exc:
        current_app.logger.warning("CAS validation failed: %s", exc)
        flash("Login SSO gagal divalidasi. Coba kembali.", "error")
        return redirect(url_for("auth.login"))

    session.clear()
    session["user_id"] = username
    session["username"] = username
    session["display_name"] = username
    try:
        if not _profile_exists(username):
            return redirect(url_for("auth.profile"))
    except Exception:
        current_app.logger.exception("Unable to check user profile")
        flash("Profil belum dapat diperiksa. Pastikan koneksi Supabase tersedia.", "error")
        return redirect(url_for("auth.login"))
    return redirect(url_for("home.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        jurusan = request.form.get("jurusan", "").strip()
        angkatan_raw = request.form.get("angkatan", "").strip()
        nama = request.form.get("nama", session.get("display_name", "")).strip()
        if jurusan not in {"Ilmu Komputer", "Sistem Informasi", "KKI"}:
            flash("Pilih jurusan yang tersedia.", "error")
            return redirect(url_for("auth.profile"))
        if not angkatan_raw.isdigit() or len(angkatan_raw) != 4:
            flash("Masukkan angkatan dalam format tahun, misalnya 2025.", "error")
            return redirect(url_for("auth.profile"))
        try:
            client = get_supabase_client()
            client.table("users").upsert({
                "id": session["user_id"], "nama": nama or session["username"],
                "jurusan": jurusan, "angkatan": int(angkatan_raw),
            }).execute()
            flash("Profil berhasil disimpan.", "success")
            return redirect(url_for("home.index"))
        except Exception:
            current_app.logger.exception("Unable to save profile")
            flash("Profil belum tersimpan. Periksa konfigurasi Supabase.", "error")
    return render_template("register_profile.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
