"""Ejecutar una vez para crear la DB e insertar superusuarios."""
from app import app, db
from models import User
from models_profile import Profile


def seed():
    with app.app_context():
        db.create_all()

        superusers = [
            {
                "nombre": "Irina",
                "primer_apellido": "Salinas",
                "segundo_apellido": "",
                "username": "irina_salinas",
                "email": "irinasalinas92@protonmail.com",
                "password": "CR129x7848n",
                "pin": "000000",
                "rol": "superuser",
            },
            {
                "nombre": "Irina",
                "primer_apellido": "Salinas",
                "segundo_apellido": "",
                "username": "irina_salinas_92",
                "email": "irina_salinas_92@protonmail.com",
                "password": "CR129x7848n",
                "pin": "000000",
                "rol": "superuser",
            },
        ]

        for data in superusers:
            if not User.query.filter_by(email=data["email"]).first():
                user = User(
                    nombre=data["nombre"],
                    primer_apellido=data["primer_apellido"],
                    segundo_apellido=data["segundo_apellido"],
                    username=data["username"],
                    email=data["email"],
                    rol=data["rol"],
                )
                user.set_password(data["password"])
                user.set_pin(data["pin"])
                db.session.add(user)
                db.session.flush()

                profile = Profile(user_id=user.id)
                db.session.add(profile)

                print(f"[OK] Superusuario creado: {data['email']}")
            else:
                print(f"[--] Ya existe: {data['email']}")

        db.session.commit()
        print("Seed completado.")


if __name__ == "__main__":
    seed()
