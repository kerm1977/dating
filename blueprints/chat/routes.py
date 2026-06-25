from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from extensions import db
from models_profile import Match
from models_chat import Message

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/")
@login_required
def chat_list():
    matches = (Match.query
               .filter((Match.user1_id == current_user.id) |
                       (Match.user2_id == current_user.id))
               .all())
    return render_template("chat.html", matches=matches, active_match=None,
                           messages=[])


@chat_bp.route("/<int:match_id>")
@login_required
def chat_room(match_id):
    match = db.session.get(Match, match_id)
    if not match:
        abort(404)
    if match.user1_id != current_user.id and match.user2_id != current_user.id:
        abort(403)

    matches = (Match.query
               .filter((Match.user1_id == current_user.id) |
                       (Match.user2_id == current_user.id))
               .all())

    messages = (Message.query
                .filter_by(match_id=match_id)
                .order_by(Message.created_at.asc())
                .all())

    for m in messages:
        if m.sender_id != current_user.id:
            m.leido = True
    db.session.commit()

    return render_template("chat.html", matches=matches,
                           active_match=match, messages=messages)
