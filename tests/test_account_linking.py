"""Focused mocked tests for the one-time student credential link operation."""
import os

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "test-key")
os.environ.setdefault("STUDENT_SESSION_SECRET", "test-session-secret")

from src.database import db
from postgrest.exceptions import APIError
import pytest


class _Response:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, table, record):
        self.table = table
        self.record = record
        self.filters = []
        self.payload = None

    def update(self, payload):
        self.payload = payload
        return self

    def eq(self, field, value):
        self.filters.append(("eq", field, value))
        return self

    def is_(self, field, value):
        self.filters.append(("is", field, value))
        return self

    def execute(self):
        assert self.table == "students"
        assert self.filters == [
            ("eq", "student_id", 41),
            ("is", "username", "null"),
            ("is", "password_hash", "null"),
        ]
        # Mimic PostgREST's conditional update returning the updated row.
        if self.record.get("username") is not None or self.record.get("password_hash") is not None:
            return _Response([])
        self.record.update(self.payload)
        return _Response([dict(self.record)])


class _Supabase:
    def __init__(self, record):
        self.record = record
        self.query = None

    def table(self, name):
        self.query = _Query(name, self.record)
        return self.query


class _StatusQuery:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.selected = None
        self.student_id = None
        self.row_limit = None

    def select(self, columns):
        self.selected = columns
        return self

    def eq(self, field, value):
        assert field == "student_id"
        self.student_id = value
        return self

    def limit(self, value):
        self.row_limit = value
        return self

    def execute(self):
        if self.error:
            raise self.error
        return self.response


class _StatusSupabase:
    def __init__(self, response=None, error=None):
        self.query = _StatusQuery(response=response, error=error)

    def table(self, name):
        assert name == "students"
        return self.query


def test_existing_student_without_credentials_is_eligible(monkeypatch):
    client = _StatusSupabase(_Response([{
        "student_id": 41, "name": "A Student", "username": None, "password_hash": None
    }]))
    monkeypatch.setattr(db, "supabase", client)

    assert db.get_student_account_link_status(41) == {
        "student_id": 41, "name": "A Student", "has_credentials": False
    }
    assert client.query.selected == "student_id,name,username,password_hash"
    assert client.query.student_id == 41
    assert client.query.row_limit == 1


def test_existing_student_with_credentials_is_not_eligible(monkeypatch):
    client = _StatusSupabase(_Response([{
        "student_id": 41, "name": "A Student", "username": "a.student",
        "password_hash": "$2b$..."
    }]))
    monkeypatch.setattr(db, "supabase", client)
    assert db.get_student_account_link_status(41)["has_credentials"] is True


def test_missing_auth_columns_report_required_migration(monkeypatch):
    error = APIError({
        "code": "42703",
        "message": "column students.username does not exist",
    })
    monkeypatch.setattr(db, "supabase", _StatusSupabase(error=error))
    with pytest.raises(db.StudentAccountSchemaError, match="20261024_student_auth.sql"):
        db.get_student_account_link_status(41)


def test_other_database_errors_are_not_hidden(monkeypatch):
    error = APIError({"code": "42501", "message": "permission denied"})
    monkeypatch.setattr(db, "supabase", _StatusSupabase(error=error))
    with pytest.raises(APIError) as raised:
        db.get_student_account_link_status(41)
    assert raised.value.code == "42501"


def test_link_updates_same_row_hashes_password_and_preserves_other_fields(monkeypatch):
    record = {
        "student_id": 41,
        "name": "A Student",
        "face_embedding": [0.1, 0.2],
        "voice_embedding": [0.3],
        "attendance_marker": "preserved",
        "username": None,
        "password_hash": None,
    }
    original = dict(record)
    supabase = _Supabase(record)
    monkeypatch.setattr(db, "supabase", supabase)

    result = db.link_student_account(41, "  New.User ", "longpassword1")

    assert result["student_id"] == 41
    assert result["name"] == original["name"]
    assert result["username"] == "new.user"
    assert "password_hash" not in result
    assert record["password_hash"] != "longpassword1"
    assert db.check_pass("longpassword1", record["password_hash"])
    assert {key: record[key] for key in original if key not in {"username", "password_hash"}} == {
        key: value for key, value in original.items() if key not in {"username", "password_hash"}
    }
    assert set(supabase.query.payload) == {"username", "password_hash"}


def test_second_or_concurrent_link_does_not_replace_credentials(monkeypatch):
    record = {
        "student_id": 41,
        "name": "A Student",
        "username": "first.user",
        "password_hash": "existing-hash",
    }
    monkeypatch.setattr(db, "supabase", _Supabase(record))
    assert db.link_student_account(41, "second.user", "longpassword1") is None
    assert record["username"] == "first.user"
    assert record["password_hash"] == "existing-hash"


def test_link_rejects_invalid_username_and_password_before_database_call(monkeypatch):
    def unexpected_database_call(_):
        raise AssertionError("database should not be called")

    monkeypatch.setattr(db, "supabase", unexpected_database_call)
    with pytest.raises(ValueError):
        db.link_student_account(41, "bad username", "longpassword1")
    with pytest.raises(ValueError):
        db.link_student_account(41, "valid.user", "short1")
