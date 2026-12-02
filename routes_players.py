"""Module 1: Player registration and management."""
from uuid import uuid4

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from extensions import db
from models import Player
from validators import GENDERS, SPORTS, validate_player

players_bp = Blueprint("players", __name__, url_prefix="/players")


def _form_page(title, form, errors, player=None):
    return render_template("player_form.html", title=title, form=form, errors=errors,
                           player=player, sports=SPORTS, genders=GENDERS)


@players_bp.route("")
def list_players():
    q = request.args.get("q", "").strip()
    query = Player.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Player.full_name.ilike(like),
                                 Player.player_code.ilike(like),
                                 Player.sport.ilike(like)))
    players = query.order_by(Player.id.desc()).all()
    return render_template("players.html", players=players, q=q)


@players_bp.route("/new", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return _form_page("Register a player", {}, {})

    clean, errors = validate_player(request.form)
    if errors:
        flash("Please fix the highlighted fields.", "error")
        return _form_page("Register a player", request.form, errors)
    try:
        # Temporary code first; the real code is built from the new database id.
        player = Player(player_code=f"TMP-{uuid4().hex[:12]}", **clean)
        db.session.add(player)
        db.session.flush()
        player.player_code = f"PLY-{player.id:04d}"
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        errors = {"email": "This email address is already registered."}
        return _form_page("Register a player", request.form, errors)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Player registration failed")
        flash("A database error occurred. The player was not saved.", "error")
        return _form_page("Register a player", request.form, {})
    flash(f"Player {player.full_name} registered with ID {player.player_code}.", "success")
    return redirect(url_for("players.list_players"))


@players_bp.route("/<int:player_id>/edit", methods=["GET", "POST"])
def edit(player_id):
    player = db.get_or_404(Player, player_id)
    if request.method == "GET":
        form = {"full_name": player.full_name, "age": player.age, "gender": player.gender,
                "contact": player.contact, "email": player.email, "sport": player.sport,
                "registration_date": player.registration_date.isoformat()}
        return _form_page("Edit player", form, {}, player)

    clean, errors = validate_player(request.form, existing_id=player.id)
    if errors:
        flash("Please fix the highlighted fields.", "error")
        return _form_page("Edit player", request.form, errors, player)
    try:
        for field, value in clean.items():
            setattr(player, field, value)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _form_page("Edit player", request.form,
                          {"email": "This email address is already registered."}, player)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Player update failed")
        flash("A database error occurred. Changes were not saved.", "error")
        return _form_page("Edit player", request.form, {}, player)
    flash("Player details updated.", "success")
    return redirect(url_for("players.list_players"))


@players_bp.route("/<int:player_id>/delete", methods=["POST"])
def delete(player_id):
    player = db.get_or_404(Player, player_id)
    try:
        db.session.delete(player)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Player delete failed")
        flash("A database error occurred. The player was not deleted.", "error")
        return redirect(url_for("players.list_players"))
    flash(f"Player {player.player_code} deleted.", "success")
    return redirect(url_for("players.list_players"))
