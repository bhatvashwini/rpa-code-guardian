# Tests for login_bot/login.py. They use temporary files only, never the real
# login_bot/user.json or login_bot/bot.log.

import json
import logging

import pytest

import login

# Sample users whose names have letters outside plain English.
SAMPLE_USERS = {"José": 0, "Ananyā": 2}


# Writes the sample users to a temporary user.json, saved as UTF-8, and points
# login.py at it. pytest deletes the folder and undoes the change afterwards.
@pytest.fixture
def users_file(tmp_path, monkeypatch):
    path = tmp_path / "user.json"
    with open(path, "w", encoding="utf-8") as file:
        json.dump(SAMPLE_USERS, file, ensure_ascii=False, indent=4)
    monkeypatch.setattr(login, "USERS_FILE", str(path))
    return path


# Checks that a full login shows the right page and adds 1 to the login count.
# It runs once for each name in the list below.
@pytest.mark.parametrize(
    "name, expected_page",
    [
        ("José", "username_and_password"),  # count 0, so a first-time user
        ("Ananyā", "password_only"),        # count 2, so a returning user
    ],
    ids=["jose", "ananya"],
)
def test_run_login_shows_page_and_adds_one(users_file, caplog, name, expected_page):
    caplog.set_level(logging.INFO)

    login.run_login(name)

    assert f"User '{name}' was shown the '{expected_page}' page" in caplog.text

    with open(users_file, "r", encoding="utf-8") as file:
        users = json.load(file)
    assert users[name] == SAMPLE_USERS[name] + 1


# Checks that a user.json saved in the old Windows encoding (cp1252), not UTF-8,
# is handled as a system exception: no crash, an ERROR in the log, file untouched.
def test_run_login_logs_error_for_non_utf8_file(tmp_path, monkeypatch, caplog):
    path = tmp_path / "user.json"
    with open(path, "w", encoding="cp1252") as file:
        json.dump({"José": 0}, file, ensure_ascii=False)
    original_bytes = path.read_bytes()
    monkeypatch.setattr(login, "USERS_FILE", str(path))
    caplog.set_level(logging.INFO)

    login.run_login("José")

    errors = []
    for record in caplog.records:
        if record.levelno == logging.ERROR:
            errors.append(record.getMessage())
    assert errors == ["System exception: user.json is not valid UTF-8"]
    assert path.read_bytes() == original_bytes


# Checks that list_users handles a user.json saved in cp1252, not UTF-8, as a
# system exception: it returns an empty dictionary and logs the ERROR.
def test_list_users_returns_empty_for_non_utf8_file(tmp_path, monkeypatch, caplog):
    path = tmp_path / "user.json"
    with open(path, "w", encoding="cp1252") as file:
        json.dump({"José": 0}, file, ensure_ascii=False)
    monkeypatch.setattr(login, "USERS_FILE", str(path))
    caplog.set_level(logging.INFO)

    users = login.list_users()

    assert users == {}
    errors = []
    for record in caplog.records:
        if record.levelno == logging.ERROR:
            errors.append(record.getMessage())
    assert errors == ["System exception: user.json is not valid UTF-8"]
