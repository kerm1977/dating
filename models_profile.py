from datetime import datetime
from extensions import db


class Profile(db.Model):
    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    bio = db.Column(db.Text, nullable=True)
    edad = db.Column(db.Integer, nullable=True)
    ciudad = db.Column(db.String(100), nullable=True)
    pais = db.Column(db.String(100), nullable=True)
    genero = db.Column(db.String(30), nullable=True)
    intereses = db.Column(db.Text, nullable=True)
    foto1 = db.Column(db.String(200), nullable=True)
    foto2 = db.Column(db.String(200), nullable=True)
    foto3 = db.Column(db.String(200), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship("User", back_populates="profile")

    def get_fotos(self):
        return [f for f in [self.foto1, self.foto2, self.foto3] if f]


class Like(db.Model):
    __tablename__ = "likes"

    id = db.Column(db.Integer, primary_key=True)
    liker_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    liked_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    es_pass = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    liker = db.relationship("User", foreign_keys=[liker_id], back_populates="sent_likes")
    liked = db.relationship("User", foreign_keys=[liked_id], back_populates="received_likes")

    __table_args__ = (
        db.UniqueConstraint("liker_id", "liked_id", name="uq_like"),
    )


class Match(db.Model):
    __tablename__ = "matches"

    id = db.Column(db.Integer, primary_key=True)
    user1_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    user2_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user1 = db.relationship("User", foreign_keys=[user1_id])
    user2 = db.relationship("User", foreign_keys=[user2_id])
