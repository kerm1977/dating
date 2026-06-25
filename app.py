import os
from flask import Flask, render_template, send_from_directory
from config import Config
from extensions import db, bcrypt, login_manager, migrate, socketio, mail, server_session
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    app.config["SESSION_SQLALCHEMY"] = db   # must be set after db.init_app
    server_session.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    csrf.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*", async_mode="eventlet")

    @app.route("/sw.js")
    def sw():
        return send_from_directory(app.static_folder, "sw.js",
                                   mimetype="application/javascript")

    # Import models so Alembic/migrate detects them
    from models import User, Notification
    from models_profile import Profile, Like, Match
    from models_chat import Message

    # Register blueprints
    from blueprints.auth.routes import auth_bp
    from blueprints.profile.routes import profile_bp
    from blueprints.chat.routes import chat_bp
    from blueprints.dashboard.routes import dashboard_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(profile_bp, url_prefix="/")
    app.register_blueprint(chat_bp, url_prefix="/chat")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")

    # Register SocketIO events
    from blueprints.chat import socketio_events  # noqa: F401

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        return render_template("413.html"), 413

    return app


app = create_app()

if __name__ == "__main__":
    socketio.run(app, debug=True, host="0.0.0.0", port=5000)
