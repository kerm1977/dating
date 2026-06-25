from extensions import socketio, db
from flask_socketio import join_room, leave_room, emit
from flask_login import current_user
from models_chat import Message
from models_profile import Match
from flask import request


@socketio.on("join")
def on_join(data):
    match_id = data.get("match_id")
    join_room(f"match_{match_id}")
    emit("status", {"msg": "Conectado al chat."}, room=f"match_{match_id}")


@socketio.on("leave")
def on_leave(data):
    match_id = data.get("match_id")
    leave_room(f"match_{match_id}")


@socketio.on("send_message")
def on_send_message(data):
    match_id = data.get("match_id")
    contenido = data.get("contenido", "").strip()
    if not contenido or not match_id:
        return

    match = db.session.get(Match, int(match_id))
    if not match:
        return
    if match.user1_id != current_user.id and match.user2_id != current_user.id:
        return

    msg = Message(match_id=match_id, sender_id=current_user.id,
                  contenido=contenido)
    db.session.add(msg)
    db.session.commit()

    emit("new_message", {
        "id": msg.id,
        "sender_id": current_user.id,
        "sender_username": current_user.username,
        "contenido": contenido,
        "created_at": msg.created_at.strftime("%H:%M"),
    }, room=f"match_{match_id}")
