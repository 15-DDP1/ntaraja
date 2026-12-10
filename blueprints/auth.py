from blueprints.localization import tr
import hmac
import os
import secrets
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path
import xml.etree.ElementTree as ET
from functools import wraps
from urllib.parse import urlencode, urlsplit
import requests
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from supabase_client import get_profile_client

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def _get_profile(user_id):
    client = get_profile_client()
    rows = client.table("users").select("id,nama").eq("id", user_id).limit(1).execute().data or []
    return rows[0] if rows else None


def _get_attempt_db_path():
    # Vercel bersifat read-only kecuali /tmp
    if os.getenv("VERCEL"):
        folder = Path(tempfile.gettempdir()) / "arsipanda_cas"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "cas_attempts.sqlite3"
    try:
        folder = Path(current_app.instance_path)
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "cas_attempts.sqlite3"
    except OSError:
        folder = Path(tempfile.gettempdir()) / "arsipanda_cas"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "cas_attempts.sqlite3"


@auth_bp.route("/login")
def login():
    return render_template("login.html")


@auth_bp.route("/sso")
def sso():
    service = os.environ["CAS_SERVICE_URL"].strip()
    target = urlsplit(service)
    # Start the session on the same origin that will receive the CAS ticket.
    if (target.hostname in {"localhost", "127.0.0.1"}
            and request.host_url.rstrip("/") != f"{target.scheme}://{target.netloc}"):
        return redirect(f"{target.scheme}://{target.netloc}{url_for('auth.sso')}")
    retried = request.args.get("retry") == "1"
    session.clear()
    session["cas_attempt"] = secrets.token_urlsafe(32)
    session["cas_service"] = service
    if retried:
        session["cas_retried"] = True
    server = os.getenv("CAS_SERVER", "https://sso.ui.ac.id/cas2").rstrip("/")
    return redirect(f"{server}/login?" + urlencode({"service": service}))


class CasFailure(Exception):
    pass


def _validate_ticket(ticket, service):
    server = os.getenv("CAS_SERVER", "https://sso.ui.ac.id/cas2").strip().rstrip("/")
    response = requests.get(
        f"{server}/serviceValidate",
        params={"ticket": ticket, "service": service},
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/xml, text/xml;q=0.9, */*;q=0.8",
        },
        timeout=10,
        allow_redirects=False,
    )
    ns = {"cas": "http://www.yale.edu/tp/cas"}
    try:
        root = ET.fromstring(response.content)
    except ET.ParseError:
        root = None
    if root is None or root.tag != "{http://www.yale.edu/tp/cas}serviceResponse":
        snippet = " ".join(response.text.split())[:300]
        current_app.logger.warning(
            "CAS non-XML: status=%s content_type=%s location=%s service=%s body=%r",
            response.status_code,
            response.headers.get("Content-Type"),
            response.headers.get("Location"),
            service,
            snippet,
        )
        raise CasFailure(f"HTTP {response.status_code}, {tr('respons bukan XML CAS.')}")
    failure = root.find("cas:authenticationFailure", ns)
    if failure is not None:
        code = failure.get("code", "")
        known = {"INVALID_SERVICE", "INVALID_TICKET", "INVALID_REQUEST",
                 "UNAUTHORIZED_SERVICE", "INTERNAL_ERROR", "INVALID_TICKET_SPEC"}
        reason = code if code in known else "AUTHENTICATION_FAILURE"
        message = (failure.text or "").lower()
        if reason == "INVALID_TICKET":
            if "expir" in message:
                reason += " (CAS menyebut masa berlaku tiket)"
            elif "already" in message and ("used" in message or "consumed" in message):
                reason += " (CAS menyebut tiket sudah dipakai)"
        raise CasFailure(f"HTTP {response.status_code}, {reason}.")
    if response.status_code != 200:
        raise CasFailure(f"HTTP {response.status_code}, {tr('validasi ditolak.')}")
    username = root.findtext("cas:authenticationSuccess/cas:user", "", ns).strip()
    if not username:
        raise CasFailure(tr("Identitas pengguna kosong."))
    attrs = root.find("cas:authenticationSuccess/cas:attributes", ns)
    fullname = ""
    if attrs is not None:
        fullname = (attrs.findtext("cas:nama", "", ns).strip()
                    or attrs.findtext("cas:cn", "", ns).strip())
    return username, fullname or username


def _validate_once(attempt, ticket, service):
    fingerprint = hmac.digest(str(current_app.secret_key).encode(), ticket.encode(), "sha256").hex()
    db = None
    try:
        db_path = _get_attempt_db_path()
        db = sqlite3.connect(db_path, timeout=5, isolation_level=None)
        db.execute("""CREATE TABLE IF NOT EXISTS attempts (
            attempt TEXT PRIMARY KEY, ticket TEXT NOT NULL, started REAL NOT NULL,
            username TEXT, fullname TEXT, error TEXT
        )""")
        db.execute("DELETE FROM attempts WHERE started < ?", (time.time() - 120,))
        claimed = db.execute(
            "INSERT OR IGNORE INTO attempts (attempt,ticket,started) VALUES (?,?,?)",
            (attempt, fingerprint, time.time()),
        ).rowcount
    except (OSError, sqlite3.Error) as exc:
        if db is not None:
            db.close()
        current_app.logger.warning("SQLite CAS store gagal (%r), lanjut validasi langsung.", exc)
        return _validate_ticket(ticket, service)

    with closing(db):
        if claimed:
            try:
                username, fullname = _validate_ticket(ticket, service)
            except (requests.RequestException, CasFailure) as exc:
                error = str(exc) if isinstance(exc, CasFailure) else type(exc).__name__
                try:
                    db.execute("UPDATE attempts SET error=? WHERE attempt=?", (error, attempt))
                except sqlite3.Error:
                    pass
                raise
            try:
                db.execute("UPDATE attempts SET username=?,fullname=? WHERE attempt=?",
                           (username, fullname, attempt))
            except sqlite3.Error:
                pass
            return username, fullname

        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            row = db.execute("SELECT ticket,username,fullname,error FROM attempts WHERE attempt=?",
                             (attempt,)).fetchone()
            if not row or row[0] != fingerprint:
                raise CasFailure(tr("Percobaan login sudah berubah. Mulai kembali."))
            if row[3]:
                raise CasFailure(row[3])
            if row[1]:
                return row[1], row[2]
            time.sleep(0.1)
        raise CasFailure(tr("Validasi pertama belum selesai. Mulai login kembali."))


@auth_bp.route("/callback")
def callback():
    service = session.pop("cas_service", None)
    attempt = session.pop("cas_attempt", None)
    retried = session.pop("cas_retried", False)
    if not service and session.get("user_id"):
        return redirect(url_for(session.get("cas_destination", "home.index")))
    if not service or not attempt:
        flash("Mulai login dari aplikasi ini.", "error")
        return redirect(url_for("auth.login"))
    ticket = request.args.get("ticket")
    if not ticket:
        flash("Tiket SSO tidak ditemukan. Silakan masuk kembali.", "error")
        return redirect(url_for("auth.login"))
    # Correlate validation attempts locally without logging a usable ticket.
    ref = hmac.digest(str(current_app.secret_key).encode(), ticket.encode(), "sha256").hex()[:16]
    current_app.logger.info("Mulai validasi CAS ref=%s", ref)
    try:
        username, fullname = _validate_once(attempt, ticket, service)
    except (requests.RequestException, CasFailure, sqlite3.Error, OSError) as exc:
        detail = str(exc) if isinstance(exc, CasFailure) else type(exc).__name__
        current_app.logger.warning("Validasi SSO UI gagal ref=%s: %s (%r)", ref, detail, exc)
        # Coba ulang otomatis 1x jika tiket pertama kedaluwarsa karena cold start
        if isinstance(exc, CasFailure) and "INVALID_TICKET" in detail and not retried:
            return redirect(url_for("auth.sso", retry=1))
        flash((f"UI SSO sign-in failed. {detail}" if request.cookies.get("ui_lang") == "en" else f"Login SSO UI gagal. {detail}"), "error")
        return redirect(url_for("auth.login"))

    session.clear()
    session["logout_token"] = secrets.token_urlsafe(32)
    session["user_id"] = username
    session["username"] = username
    session["display_name"] = fullname
    try:
        profile = _get_profile(username)
        if profile:
            session["display_name"] = profile.get("nama") or fullname
        else:
            session["cas_destination"] = "auth.profile"
            return redirect(url_for("auth.profile"))
    except Exception:
        session.clear()
        current_app.logger.exception("Unable to check user profile")
        flash("Profil belum dapat diperiksa. Pastikan koneksi Supabase tersedia.", "error")
        return redirect(url_for("auth.login"))
    return redirect(url_for("home.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if session.get("cas_destination") != "auth.profile":
        return redirect(url_for("prefs.profile"))
    if request.method == "POST":
        jurusan = request.form.get("jurusan", "").strip()
        angkatan_raw = request.form.get("angkatan", "").strip()
        nama = request.form.get("nama", session.get("display_name", "")).strip()
        nickname = request.form.get("nickname", "").strip()
        if len(nickname) > 40:
            flash("Nama panggilan maksimal 40 karakter.", "error")
            return render_template("register_profile.html"), 400
        if jurusan not in {"Ilmu Komputer", "Sistem Informasi", "KKI"}:
            flash("Pilih jurusan yang tersedia.", "error")
            return redirect(url_for("auth.profile"))
        if not angkatan_raw.isdigit() or len(angkatan_raw) != 4:
            flash("Masukkan angkatan dalam format tahun, misalnya 2025.", "error")
            return redirect(url_for("auth.profile"))
        try:
            client = get_profile_client()
            client.table("users").insert({
                "id": session["user_id"], "nama": nama or session["username"],
                "jurusan": jurusan, "angkatan": int(angkatan_raw), "nickname": nickname or None,
            }).execute()
            session["display_name"] = nama or session["username"]
            session.pop("cas_destination", None)
            flash("Profil berhasil disimpan.", "success")
            return redirect(url_for("home.index"))
        except Exception:
            current_app.logger.exception("Unable to save profile")
            flash("Profil belum tersimpan. Periksa konfigurasi Supabase.", "error")
    return render_template("register_profile.html")


@auth_bp.post("/logout")
@login_required
def logout():
    from flask import abort
    if not secrets.compare_digest(session.get("logout_token", ""), request.form.get("token", "")) or not session.get("logout_token"):
        abort(400)
    target = urlsplit(os.environ["CAS_SERVICE_URL"].strip())
    login_url = f"{target.scheme}://{target.netloc}{url_for('auth.login')}"
    server = os.getenv("CAS_SERVER", "https://sso.ui.ac.id/cas2").rstrip("/")
    session.clear()
    return redirect(f"{server}/logout?" + urlencode({"url": login_url}))