"""Module 1: player registration and management."""
import pytest

from conftest import VALID_PLAYER, text
from extensions import db
from models import Player


def register(client, **overrides):
    return client.post("/players/new", data={**VALID_PLAYER, **overrides})


def count_players(app):
    with app.app_context():
        return Player.query.count()


def test_valid_registration_saves_player_and_generates_id(app, client):
    resp = register(client)
    assert resp.status_code == 302
    with app.app_context():
        player = Player.query.one()
        assert player.player_code == f"PLY-{player.id:04d}"
        assert player.full_name == "Aarav Sharma"
        assert player.email == "aarav@example.com"
    page = client.get("/players")
    assert "registered with ID PLY-0001" in text(page)
    assert "Aarav Sharma" in text(page)


def test_player_ids_are_unique(app, client):
    register(client)
    register(client, email="second@example.com", full_name="Second Player")
    with app.app_context():
        codes = [p.player_code for p in Player.query.all()]
    assert len(codes) == 2 and len(set(codes)) == 2


@pytest.mark.parametrize("field,message", [
    ("full_name", "Full name is required."),
    ("age", "Age is required."),
    ("gender", "Gender is required."),
    ("contact", "Contact number is required."),
    ("email", "Email is required."),
    ("sport", "Sport is required."),
])
def test_missing_required_field_is_rejected(app, client, field, message):
    resp = register(client, **{field: ""})
    assert resp.status_code == 200
    assert message in text(resp)
    assert count_players(app) == 0


@pytest.mark.parametrize("age", ["4", "101", "0", "-5", "abc", "12.5", " "])
def test_invalid_ages_are_rejected(app, client, age):
    resp = register(client, age=age)
    assert resp.status_code == 200
    assert "Age" in text(resp)
    assert count_players(app) == 0


@pytest.mark.parametrize("age", ["5", "100"])
def test_boundary_ages_are_accepted(app, client, age):
    assert register(client, age=age).status_code == 302
    assert count_players(app) == 1


def test_duplicate_email_is_rejected_case_insensitively(app, client):
    register(client)
    resp = register(client, email="AARAV@Example.com", full_name="Other Person")
    assert resp.status_code == 200
    assert "already registered" in text(resp)
    assert count_players(app) == 1


@pytest.mark.parametrize("email", ["plainaddress", "a@b", "a@@b.com", "a b@c.com", "@example.com"])
def test_invalid_email_formats_are_rejected(app, client, email):
    resp = register(client, email=email)
    assert "valid email" in text(resp)
    assert count_players(app) == 0


@pytest.mark.parametrize("contact", ["12345", "5876543210", "98765432101", "98765abcde"])
def test_invalid_contact_numbers_are_rejected(app, client, contact):
    resp = register(client, contact=contact)
    assert "valid 10-digit mobile number" in text(resp)
    assert count_players(app) == 0


def test_contact_with_country_code_is_normalised(app, client):
    register(client, contact="+91 98765-43210")
    with app.app_context():
        assert Player.query.one().contact == "9876543210"


def test_future_registration_date_is_rejected(app, client):
    resp = register(client, registration_date="2999-01-01")
    assert "cannot be in the future" in text(resp)
    assert count_players(app) == 0


def test_blank_registration_date_defaults_to_today(app, client):
    assert register(client, registration_date="").status_code == 302
    assert count_players(app) == 1


def test_search_by_name_id_and_sport(client):
    register(client)
    register(client, full_name="Meera Iyer", email="meera@example.com", sport="Badminton")
    assert "Meera Iyer" not in text(client.get("/players?q=aarav"))
    assert "Aarav Sharma" in text(client.get("/players?q=aarav"))
    assert "Meera Iyer" in text(client.get("/players?q=badminton"))
    assert "Aarav Sharma" not in text(client.get("/players?q=badminton"))
    assert "Meera Iyer" in text(client.get("/players?q=PLY-0002"))
    assert "No players match" in text(client.get("/players?q=zzzz"))


def test_empty_state_when_no_players(client):
    assert "No players registered yet" in text(client.get("/players"))


def test_edit_player_updates_details(app, client):
    register(client)
    with app.app_context():
        pid = Player.query.one().id
    assert "Aarav Sharma" in text(client.get(f"/players/{pid}/edit"))
    resp = client.post(f"/players/{pid}/edit", data={**VALID_PLAYER, "age": "30", "sport": "Hockey"})
    assert resp.status_code == 302
    with app.app_context():
        player = db.session.get(Player, pid)
        assert (player.age, player.sport) == (30, "Hockey")


def test_edit_rejects_another_players_email(app, client):
    register(client)
    register(client, full_name="Meera Iyer", email="meera@example.com")
    with app.app_context():
        meera = Player.query.filter_by(email="meera@example.com").one().id
    resp = client.post(f"/players/{meera}/edit", data={**VALID_PLAYER, "full_name": "Meera Iyer"})
    assert "already registered" in text(resp)


def test_edit_missing_player_returns_404(client):
    assert client.get("/players/999/edit").status_code == 404


def test_delete_requires_post_and_removes_player(app, client):
    register(client)
    with app.app_context():
        pid = Player.query.one().id
    assert client.get(f"/players/{pid}/delete").status_code == 405
    assert count_players(app) == 1
    assert client.post(f"/players/{pid}/delete").status_code == 302
    assert count_players(app) == 0


def test_player_names_are_escaped_in_html(app, client):
    with app.app_context():
        db.session.add(Player(player_code="PLY-X", full_name="<script>alert(1)</script>", age=20,
                              gender="Male", contact="9876543210", email="x@example.com",
                              sport="Cricket"))
        db.session.commit()
    page = text(client.get("/players"))
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page
