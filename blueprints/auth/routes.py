import json
import base64
import os
from datetime import datetime
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, session, send_file, current_app)
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db, bcrypt
from models import User
from models_profile import Profile
from cryptography.fernet import Fernet
import io

auth_bp = Blueprint("auth", __name__)

CENTRAL_CODES = [
    ("GT", "+502", "Guatemala"),
    ("BZ", "+501", "Belice"),
    ("HN", "+504", "Honduras"),
    ("SV", "+503", "El Salvador"),
    ("NI", "+505", "Nicaragua"),
    ("CR", "+506", "Costa Rica"),
    ("PA", "+507", "Panamá"),
    ("MX", "+52",  "México"),
]


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("profile.inicio"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password) and user.activo:
            login_user(user, remember=False)
            flash("¡Bienvenido de nuevo!", "success")
            return redirect(url_for("profile.inicio"))
        flash("Correo o contraseña incorrectos.", "danger")
    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("profile.inicio"))
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        p_apellido = request.form.get("primer_apellido", "").strip()
        s_apellido = request.form.get("segundo_apellido", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        area_code = request.form.get("area_code", "").strip()
        telefono = request.form.get("telefono", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        pin = request.form.get("pin", "").strip()

        if User.query.filter_by(email=email).first():
            flash("Este email ya está registrado.", "danger")
            return render_template("registro.html", codes=CENTRAL_CODES)
        if User.query.filter_by(username=username).first():
            flash("Este nombre de usuario ya está en uso.", "danger")
            return render_template("registro.html", codes=CENTRAL_CODES)
        if password != confirm:
            flash("Las contraseñas no coinciden.", "danger")
            return render_template("registro.html", codes=CENTRAL_CODES)
        if len(pin) != 6 or not pin.isdigit():
            flash("El PIN debe ser de exactamente 6 dígitos.", "danger")
            return render_template("registro.html", codes=CENTRAL_CODES)

        user = User(nombre=nombre, primer_apellido=p_apellido,
                    segundo_apellido=s_apellido, username=username,
                    email=email, area_code=area_code, telefono=telefono)
        user.set_password(password)
        user.set_pin(pin)
        db.session.add(user)
        db.session.flush()

        profile = Profile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()

        key_data = _generate_key_file(user, password, pin)
        session["pending_key"] = key_data
        session["pending_key_user"] = user.id

        flash("¡Cuenta creada! Descarga tu llave de seguridad.", "success")
        return redirect(url_for("auth.download_key"))

    return render_template("registro.html", codes=CENTRAL_CODES)


@auth_bp.route("/download-key")
def download_key():
    if "pending_key" not in session:
        return redirect(url_for("auth.login"))
    return render_template("download_key.html")


@auth_bp.route("/download-key/file")
def download_key_file():
    key_b64 = session.pop("pending_key", None)
    session.pop("pending_key_user", None)
    if not key_b64:
        flash("Llave no disponible.", "danger")
        return redirect(url_for("auth.login"))
    raw = base64.b64decode(key_b64.encode())
    buf = io.BytesIO(raw)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="matchapp_key.key",
                     mimetype="application/octet-stream")


@auth_bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    return render_template("forgotPass.html")


@auth_bp.route("/forgot/verify-key", methods=["POST"])
def verify_key():
    key_file = request.files.get("key_file")
    pin = request.form.get("pin", "").strip()
    if not key_file:
        flash("Debes subir tu archivo llave.", "danger")
        return redirect(url_for("auth.forgot"))
    try:
        raw = key_file.read()
        data = _decrypt_key_file(raw)
        user = User.query.filter_by(email=data["email"]).first()
        if not user or not user.check_pin(pin):
            flash("PIN o llave incorrectos.", "danger")
            return redirect(url_for("auth.forgot"))
        session["reset_user_id"] = user.id
        flash("Verificación exitosa. Ingresa tu nueva contraseña.", "success")
        return redirect(url_for("auth.reset_password"))
    except Exception:
        flash("Archivo llave inválido o corrupto.", "danger")
        return redirect(url_for("auth.forgot"))


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    user_id = session.get("reset_user_id")
    if not user_id:
        return redirect(url_for("auth.forgot"))
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if password != confirm:
            flash("Las contraseñas no coinciden.", "danger")
            return render_template("reset_password.html")
        user = db.session.get(User, user_id)
        user.set_password(password)
        db.session.commit()
        session.pop("reset_user_id", None)
        flash("Contraseña actualizada correctamente.", "success")
        return redirect(url_for("auth.login"))
    return render_template("reset_password.html")


def _generate_key_file(user, password, pin):
    fernet_key = Fernet.generate_key()
    f = Fernet(fernet_key)
    payload = json.dumps({
        "email": user.email,
        "username": user.username,
        "nombre": user.nombre,
        "created": datetime.utcnow().isoformat(),
        "password_hint": base64.b64encode(password[:3].encode()).decode(),
    }).encode()
    token = f.encrypt(payload)
    bundle = json.dumps({
        "k": fernet_key.decode(),
        "t": token.decode(),
    }).encode()
    return base64.b64encode(bundle).decode()


def _decrypt_key_file(raw):
    bundle = json.loads(base64.b64decode(raw).decode())
    f = Fernet(bundle["k"].encode())
    payload = json.loads(f.decrypt(bundle["t"].encode()).decode())
    return payload
