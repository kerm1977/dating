from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import User, Notification
from models_profile import Profile

dashboard_bp = Blueprint("dashboard", __name__)


def _require_admin():
    if current_user.rol not in ("admin", "superuser"):
        abort(403)


@dashboard_bp.route("/")
@login_required
def index():
    _require_admin()
    users = User.query.order_by(User.created_at.desc()).all()
    notifs = Notification.query.order_by(Notification.created_at.desc()).limit(20).all()
    stats = {
        "total": User.query.count(),
        "activos": User.query.filter_by(activo=True).count(),
        "superusers": User.query.filter_by(rol="superuser").count(),
        "admins": User.query.filter_by(rol="admin").count(),
    }
    return render_template("dashboard.html", users=users, notifs=notifs, stats=stats)


@dashboard_bp.route("/toggle/<int:uid>", methods=["POST"])
@login_required
def toggle_user(uid):
    _require_admin()
    user = db.session.get(User, uid)
    if not user:
        abort(404)
    user.activo = not user.activo
    db.session.commit()
    estado = "activado" if user.activo else "desactivado"
    flash(f"Usuario {user.username} {estado}.", "info")
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/rol/<int:uid>", methods=["POST"])
@login_required
def change_rol(uid):
    _require_admin()
    user = db.session.get(User, uid)
    if not user:
        abort(404)
    nuevo_rol = request.form.get("rol", "regular")
    if nuevo_rol in ("regular", "admin", "superuser"):
        user.rol = nuevo_rol
        db.session.commit()
        flash(f"Rol de {user.username} actualizado a {nuevo_rol}.", "success")
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/usuarios")
@login_required
def usuarios():
    _require_admin()
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    PER_PAGE = 10

    base_q = User.query.outerjoin(Profile)

    if q:
        like = f"%{q}%"
        base_q = base_q.filter(
            db.or_(
                User.nombre.ilike(like),
                User.primer_apellido.ilike(like),
                User.segundo_apellido.ilike(like),
                User.username.ilike(like),
                User.email.ilike(like),
                User.area_code.ilike(like),
                User.telefono.ilike(like),
                Profile.ciudad.ilike(like),
                Profile.pais.ilike(like),
                Profile.genero.ilike(like),
                Profile.intereses.ilike(like),
                Profile.bio.ilike(like),
                db.cast(Profile.edad, db.String).ilike(like),
            )
        )

    base_q = base_q.order_by(User.nombre.asc(), User.primer_apellido.asc())
    pagination = base_q.paginate(page=page, per_page=PER_PAGE, error_out=False)

    if "application/json" in request.headers.get("Accept", ""):
        def _row(u):
            p = u.profile
            return {
                "id": u.id,
                "nombre": u.nombre,
                "primer_apellido": u.primer_apellido,
                "segundo_apellido": u.segundo_apellido or "",
                "username": u.username,
                "email": u.email,
                "area_code": u.area_code or "",
                "telefono": u.telefono or "",
                "rol": u.rol,
                "activo": u.activo,
                "created_at": u.created_at.strftime("%d/%m/%Y"),
                "edad": p.edad if p else None,
                "ciudad": p.ciudad if p else "",
                "pais": p.pais if p else "",
                "genero": p.genero if p else "",
            }
        return jsonify({
            "users": [_row(u) for u in pagination.items],
            "total": pagination.total,
            "pages": pagination.pages,
            "page": page,
            "has_prev": pagination.has_prev,
            "has_next": pagination.has_next,
        })

    return render_template("usuarios.html",
                           pagination=pagination,
                           users=pagination.items,
                           q=q)


@dashboard_bp.route("/delete/<int:uid>", methods=["POST"])
@login_required
def delete_user(uid):
    _require_admin()
    if current_user.rol != "superuser":
        abort(403)
    user = db.session.get(User, uid)
    if not user:
        abort(404)
    if user.id == current_user.id:
        flash("No puedes eliminarte a ti mismo.", "danger")
        return redirect(url_for("dashboard.usuarios"))
    if user.rol == "superuser":
        flash("No puedes eliminar a otro superusuario.", "danger")
        return redirect(url_for("dashboard.usuarios"))
    username = user.username
    db.session.delete(user)
    db.session.commit()
    flash(f"Usuario @{username} eliminado permanentemente.", "success")
    return redirect(url_for("dashboard.usuarios"))


@dashboard_bp.route("/notif", methods=["POST"])
@login_required
def send_notif():
    _require_admin()
    titulo = request.form.get("titulo", "").strip()
    mensaje = request.form.get("mensaje", "").strip()
    tipo = request.form.get("tipo", "info")
    destinatario = request.form.get("destinatario", "all")

    if not titulo or not mensaje:
        flash("Titulo y mensaje son requeridos.", "danger")
        return redirect(url_for("dashboard.index"))

    if destinatario == "all":
        users = User.query.filter_by(activo=True).all()
        for u in users:
            notif = Notification(user_id=u.id, titulo=titulo, mensaje=mensaje,
                                 tipo=tipo, es_grupal=True)
            db.session.add(notif)
    else:
        uid = int(destinatario)
        notif = Notification(user_id=uid, titulo=titulo, mensaje=mensaje, tipo=tipo)
        db.session.add(notif)

    db.session.commit()
    flash("Notificación enviada.", "success")
    return redirect(url_for("dashboard.index"))
