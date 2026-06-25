from datetime import datetime
from extensions import db, bcrypt, login_manager
from flask_login import UserMixin


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), nullable=False)
    primer_apellido = db.Column(db.String(50), nullable=False)
    segundo_apellido = db.Column(db.String(50), nullable=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    area_code = db.Column(db.String(10), nullable=True)
    telefono = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    pin_hash = db.Column(db.String(256), nullable=True)
    rol = db.Column(db.String(20), default="regular")  # regular, admin, superuser
    activo = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    theme = db.Column(db.String(20), default="light")
    remember_token = db.Column(db.String(256), nullable=True)

    profile = db.relationship("Profile", back_populates="user", uselist=False,
                              cascade="all, delete-orphan")
    sent_likes = db.relationship("Like", foreign_keys="Like.liker_id",
                                 back_populates="liker", cascade="all, delete-orphan")
    received_likes = db.relationship("Like", foreign_keys="Like.liked_id",
                                     back_populates="liked", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user",
                                    cascade="all, delete-orphan")
    messages_sent = db.relationship("Message", foreign_keys="Message.sender_id",
                                    back_populates="sender", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def set_pin(self, pin):
        self.pin_hash = bcrypt.generate_password_hash(pin).decode("utf-8")

    def check_pin(self, pin):
        return bcrypt.check_password_hash(self.pin_hash, pin)

    def __repr__(self):
        return f"<User {self.username}>"


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    titulo = db.Column(db.String(120), nullable=False)
    mensaje = db.Column(db.Text, nullable=False)
    tipo = db.Column(db.String(30), default="info")  # info, warning, success, error
    leida = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    es_grupal = db.Column(db.Boolean, default=False)

    user = db.relationship("User", back_populates="notifications")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
