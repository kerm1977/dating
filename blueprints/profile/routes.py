import os
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, current_app, jsonify, make_response)
from flask_login import login_required, current_user, login_user
from extensions import db
from models import User
from models_profile import Profile, Like, Match
from PIL import Image
import io

profile_bp = Blueprint("profile", __name__)

ALLOWED_EXT = {"jpg", "jpeg", "png", "webp"}
MAX_FOTO_KB = 800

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


def _allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def _save_foto(file_obj, user_id, slot):
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    ext = file_obj.filename.rsplit(".", 1)[1].lower()
    filename = f"u{user_id}_foto{slot}.{ext}"
    path = os.path.join(upload_dir, filename)

    img = Image.open(file_obj)
    img.save(path, optimize=True, quality=85)
    return f"uploads/{filename}"


@profile_bp.route("/")
@login_required
def inicio():
    shown = {l.liked_id for l in current_user.sent_likes}
    shown.add(current_user.id)
    candidates = (User.query
                  .filter(User.id.notin_(shown), User.activo == True)
                  .join(Profile)
                  .limit(20).all())
    return render_template("inicio.html", candidates=candidates)


@profile_bp.route("/like/<int:uid>", methods=["POST"])
@login_required
def like(uid):
    es_pass = request.form.get("pass") == "1"
    existing = Like.query.filter_by(liker_id=current_user.id, liked_id=uid).first()
    is_match = False
    if not existing:
        like_obj = Like(liker_id=current_user.id, liked_id=uid, es_pass=es_pass)
        db.session.add(like_obj)
        db.session.flush()

        if not es_pass:
            mutual = Like.query.filter_by(liker_id=uid, liked_id=current_user.id,
                                          es_pass=False).first()
            if mutual:
                match = Match(user1_id=current_user.id, user2_id=uid)
                db.session.add(match)
                is_match = True
                flash("¡Es un Match! 💘", "success")

        db.session.commit()

    if "application/json" in request.headers.get("Accept", ""):
        return jsonify({"ok": True, "match": is_match})
    return redirect(url_for("profile.inicio"))


@profile_bp.route("/reset-vistos", methods=["POST"])
@login_required
def reset_vistos():
    Like.query.filter_by(liker_id=current_user.id, es_pass=True).delete()
    db.session.commit()
    flash("¡Perfiles reiniciados! Puedes volver a descubrir personas.", "success")
    return redirect(url_for("profile.inicio"))


@profile_bp.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    profile = current_user.profile
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        primer_apellido = request.form.get("primer_apellido", "").strip()
        segundo_apellido = request.form.get("segundo_apellido", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        area_code = request.form.get("area_code", "").strip()
        telefono = request.form.get("telefono", "").strip()

        if email != current_user.email:
            if User.query.filter(User.id != current_user.id, User.email == email).first():
                flash("Ese email ya está en uso por otra cuenta.", "danger")
                return redirect(url_for("profile.perfil"))
        if username != current_user.username:
            if User.query.filter(User.id != current_user.id, User.username == username).first():
                flash("Ese nombre de usuario ya está en uso.", "danger")
                return redirect(url_for("profile.perfil"))

        current_user.nombre = nombre
        current_user.primer_apellido = primer_apellido
        current_user.segundo_apellido = segundo_apellido or None
        current_user.username = username
        current_user.email = email
        current_user.area_code = area_code or None
        current_user.telefono = telefono or None

        profile.bio = request.form.get("bio", "")
        profile.edad = request.form.get("edad") or None
        profile.ciudad = request.form.get("ciudad", "")
        profile.pais = request.form.get("pais", "")
        profile.genero = request.form.get("genero", "")
        profile.intereses = request.form.get("intereses", "")

        for slot in [1, 2, 3]:
            if request.form.get(f"delete_foto{slot}") == "1":
                old = getattr(profile, f"foto{slot}")
                if old:
                    old_path = os.path.join(current_app.config["UPLOAD_FOLDER"],
                                            os.path.basename(old))
                    if os.path.exists(old_path):
                        os.remove(old_path)
                setattr(profile, f"foto{slot}", None)
                continue

            f = request.files.get(f"foto{slot}")
            if f and f.filename and _allowed(f.filename):
                raw = f.read()
                if len(raw) > MAX_FOTO_KB * 1024:
                    flash(f"Foto {slot} supera {MAX_FOTO_KB}KB. Usa el compresor.", "warning")
                    continue
                f.seek(0)
                ruta = _save_foto(f, current_user.id, slot)
                setattr(profile, f"foto{slot}", ruta)

        db.session.commit()
        flash("Perfil actualizado correctamente.", "success")
        return redirect(url_for("profile.perfil"))

    return render_template("perfil.html", profile=profile, codes=CENTRAL_CODES)


@profile_bp.route("/perfil/compress", methods=["POST"])
@login_required
def compress_image():
    f = request.files.get("imagen")
    quality = int(request.form.get("quality", 75))
    if not f or not _allowed(f.filename):
        return jsonify({"error": "Archivo inválido"}), 400

    img = Image.open(f)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    buf.seek(0)

    from flask import send_file
    return send_file(buf, mimetype="image/jpeg",
                     as_attachment=True, download_name="imagen_comprimida.jpg")


@profile_bp.route("/ajustes")
@login_required
def ajustes():
    return render_template("ajustes.html")
