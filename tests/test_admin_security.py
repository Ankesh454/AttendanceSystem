"""Focused tests for admin permission checks and password handling."""
import bcrypt
import pytest

from src.admin import service
from src.database import db
from postgrest.exceptions import APIError


class Session(dict):
    pass


def test_admin_data_operations_require_authenticated_admin(monkeypatch):
    monkeypatch.setattr(service.st, "session_state", Session({"is_logged_in": True, "user_role": "teacher", "teacher_data": {"teacher_id": 7}}))
    with pytest.raises(PermissionError):
        service.require_admin()
    with pytest.raises(PermissionError):
        service.dashboard_data()


def test_admin_data_operations_accept_admin_session(monkeypatch):
    monkeypatch.setattr(service.st, "session_state", Session({
        "is_logged_in": True, "user_role": "admin", "admin_data": {"admin_id": 2}
    }))
    service.require_admin()


def test_admin_passwords_are_bcrypt_hashed_and_minimum_is_enforced():
    encoded = service._hash_password("correct-horse-battery7")
    assert bcrypt.checkpw(b"correct-horse-battery7", encoded.encode("ascii"))
    assert encoded != "correct-horse-battery7"
    with pytest.raises(ValueError):
        service._hash_password("short1")


def test_students_and_teachers_cannot_call_admin_attendance_correction(monkeypatch):
    monkeypatch.setattr(service.st, "session_state", Session({
        "is_logged_in": True, "user_role": "student", "student_data": {"student_id": 41}
    }))
    with pytest.raises(PermissionError):
        service.correct_attendance(8, True)


def test_teacher_cannot_mark_attendance_without_teacher_session(monkeypatch):
    monkeypatch.setattr(db.st, "session_state", Session({
        "is_logged_in": True, "user_role": "student", "student_data": {"student_id": 41}
    }))
    with pytest.raises(PermissionError):
        db.create_attendance([{"student_id": 41, "subject_id": 3, "timestamp": "2026-10-25T12:00:00", "is_present": True}])


def test_student_cannot_change_another_students_enrollment(monkeypatch):
    monkeypatch.setattr(db.st, "session_state", Session({
        "is_logged_in": True, "user_role": "student", "student_data": {"student_id": 41}
    }))
    with pytest.raises(PermissionError):
        db.unenroll_student_to_subject(42, 3)


def test_admin_provisioning_rejects_wrong_operator_token_before_database(monkeypatch):
    monkeypatch.setattr(service, "get_secret", lambda key: "correct-private-token")

    class NoDatabaseAccess:
        def table(self, name):
            raise AssertionError("invalid token must be rejected before a database call")

    monkeypatch.setattr(service, "supabase", NoDatabaseAccess())
    with pytest.raises(PermissionError):
        service.provision_admin("wrong-token", "Chosen Admin", "chosen.admin", "strong-password123")


def test_env_admin_login_checks_bcrypt_hash_without_database(monkeypatch):
    password = "configured-admin-pass1"
    encoded = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode("ascii")
    configured = {
        "ADMIN_USERNAME": "chosen.admin",
        "ADMIN_PASSWORD_HASH": encoded,
        "ADMIN_NAME": "Chosen Admin",
    }
    monkeypatch.setattr(service, "get_secret", lambda key: configured.get(key))

    class NoDatabaseAccess:
        def table(self, name):
            raise AssertionError("environment administrator login must not require a DB row")

    monkeypatch.setattr(service, "supabase", NoDatabaseAccess())
    profile = service.admin_login("Chosen.Admin", password)
    assert profile == {
        "admin_id": "env-admin",
        "name": "Chosen Admin",
        "username": "chosen.admin",
        "is_active": True,
    }
    assert service.admin_login("chosen.admin", "wrong-password") is None


def test_dashboard_snapshot_retries_without_optional_missing_status_column(monkeypatch):
    monkeypatch.setattr(service.st, "session_state", Session({
        "is_logged_in": True, "user_role": "admin", "admin_data": {"admin_id": 2}
    }))
    calls = []

    def snapshot(table, columns, order_by):
        calls.append(list(columns))
        if "is_active" in columns:
            raise APIError({"code": "42703", "message": "column students.is_active does not exist", "details": None, "hint": None})
        return [{"student_id": 1}], 1, set(columns)

    monkeypatch.setattr(service, "_snapshot_columns", snapshot)
    rows, count, available = service._table_snapshot("students", "student_id,name,is_active", "student_id")
    assert calls == [["student_id", "name", "is_active"], ["student_id", "name"]]
    assert rows == [{"student_id": 1}] and count == 1
    assert "is_active" not in available


def test_teacher_login_accepts_database_password_hash_column(monkeypatch):
    encoded = bcrypt.hashpw(b"TeacherPass123", bcrypt.gensalt()).decode("ascii")

    class Query:
        def select(self, *_args, **_kwargs): return self
        def ilike(self, *_args, **_kwargs): return self
        def execute(self):
            return type("Response", (), {"data": [{"teacher_id": 7, "username": "teacher.one",
                                                    "name": "Teacher", "password_hash": encoded,
                                                    "is_active": True}]})()

    class Client:
        def table(self, _name): return Query()

    monkeypatch.setattr(db, "supabase", Client())
    profile = db.teacher_login("teacher.one", "TeacherPass123")
    assert profile["teacher_id"] == 7
    assert "password_hash" not in profile


def test_database_admin_login_tolerates_legacy_table_without_active_column(monkeypatch):
    encoded = bcrypt.hashpw(b"DatabaseAdmin123", bcrypt.gensalt()).decode("ascii")
    requested = []

    class Query:
        def __init__(self): self.selection = ""
        def select(self, columns):
            self.selection = columns
            requested.append(columns)
            return self
        def eq(self, *_args): return self
        def limit(self, *_args): return self
        def execute(self):
            if "is_active" in self.selection:
                raise APIError({"code": "42703", "message": "column admins.is_active does not exist", "details": None, "hint": None})
            return type("Response", (), {"data": [{"admin_id": 8, "name": "DB Admin",
                                                    "username": "db.admin", "password_hash": encoded}]})()

    class Client:
        def table(self, _name): return Query()

    monkeypatch.setattr(service, "get_secret", lambda _key: None)
    monkeypatch.setattr(service, "supabase", Client())
    profile = service.admin_login("DB.Admin", "DatabaseAdmin123")
    assert profile["admin_id"] == 8
    assert "password_hash" not in profile
    assert len(requested) == 2
