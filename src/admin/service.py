"""Admin authentication and database operations.

Every management operation checks the server-side Streamlit role before making
its Supabase request. The migration's RLS changes remain a required deployment
step because this application uses its own (non-Supabase-Auth) sessions.
"""
import hmac
import re

import bcrypt
import streamlit as st
from postgrest.exceptions import APIError

from src.database.config import get_secret, supabase


class AdminSchemaError(RuntimeError):
    pass


def _is_missing_column(error, column):
    message = " ".join(str(value or "") for value in (
        getattr(error, "message", None), getattr(error, "details", None)
    )).lower()
    return getattr(error, "code", None) in {"42703", "PGRST204"} and column.lower() in message


def require_admin():
    if not (
        st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "admin"
        and st.session_state.get("admin_data", {}).get("admin_id")
    ):
        raise PermissionError("Admin authentication is required for this operation.")


def _hash_password(password):
    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        raise ValueError("Admin passwords must be 12–72 UTF-8 bytes.")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def _schema_error(error):
    if getattr(error, "code", None) in {"42P01", "PGRST205"}:
        raise AdminSchemaError("Admin tables are not installed; apply migrations/20261025_admin_dashboard.sql.") from error


def admin_exists():
    if get_secret("ADMIN_USERNAME") and get_secret("ADMIN_PASSWORD_HASH"):
        return True
    try:
        return bool(supabase.table("admins").select("admin_id").limit(1).execute().data)
    except APIError as error:
        _schema_error(error)
        raise


def provision_admin(setup_token, name, username, password):
    """Create an explicitly provisioned admin from a trusted server process."""
    expected = get_secret("ADMIN_SETUP_TOKEN")
    if not expected or not setup_token or not hmac.compare_digest(str(expected), str(setup_token)):
        raise PermissionError("Admin provisioning token is invalid or not configured.")
    clean_name, clean_username = name.strip(), username.strip().lower()
    _validate_identity(clean_name, clean_username)
    try:
        response = supabase.table("admins").insert({
            "name": clean_name,
            "username": clean_username,
            "password_hash": _hash_password(password),
        }).select("admin_id,name,username").execute()
    except APIError as error:
        _schema_error(error)
        raise
    if not response.data:
        raise RuntimeError("Admin account was not provisioned.")
    return _admin_profile(response.data[0])


def is_env_admin():
    admin = st.session_state.get("admin_data") or {}
    return bool(admin.get("is_env_admin") or str(admin.get("admin_id")) == "env-admin")


def get_admin_by_id(admin_id):
    if not admin_id:
        return None
    if str(admin_id) == "env-admin":
        env_username = (get_secret("ADMIN_USERNAME") or "").strip().lower()
        if not env_username:
            return None
        return {
            "admin_id": "env-admin",
            "name": get_secret("ADMIN_NAME") or "Administrator",
            "username": env_username,
            "is_active": True,
            "is_env_admin": True,
        }
    try:
        rows = (
            supabase.table("admins")
            .select("admin_id,name,username,is_active")
            .eq("admin_id", admin_id)
            .limit(1)
            .execute()
            .data
        )
        if rows:
            profile = rows[0]
            profile["is_env_admin"] = False
            return profile
    except Exception:
        pass
    return None


def admin_login(username, password):
    normalized = username.strip().lower()
    env_username = (get_secret("ADMIN_USERNAME") or "").strip().lower()
    env_password = get_secret("ADMIN_PASSWORD") or ""
    env_password_hash = get_secret("ADMIN_PASSWORD_HASH") or ""

    if env_username and (env_password or env_password_hash) and normalized == env_username:
        matched = False
        # 1. Direct password match (from ADMIN_PASSWORD in .env)
        if env_password and hmac.compare_digest(password.encode("utf-8"), env_password.encode("utf-8")):
            matched = True
        # 2. Bcrypt hash match (from ADMIN_PASSWORD_HASH in .env)
        elif env_password_hash:
            try:
                if bcrypt.checkpw(password.encode("utf-8"), env_password_hash.encode("ascii")):
                    matched = True
            except (ValueError, TypeError, AttributeError):
                # Fallback if user put plain-text password into ADMIN_PASSWORD_HASH
                if hmac.compare_digest(password.encode("utf-8"), env_password_hash.encode("utf-8")):
                    matched = True

        if matched:
            return {
                "admin_id": "env-admin",
                "name": get_secret("ADMIN_NAME") or "Administrator",
                "username": env_username,
                "is_active": True,
                "is_env_admin": True,
            }
        return None

    try:
        try:
            rows = supabase.table("admins").select("admin_id,name,username,password_hash,is_active").eq("username", normalized).limit(1).execute().data
        except APIError as error:
            if not _is_missing_column(error, "is_active"):
                raise
            rows = supabase.table("admins").select("admin_id,name,username,password_hash").eq("username", normalized).limit(1).execute().data
    except APIError as error:
        _schema_error(error)
        raise
    if not rows:
        return None
    row = rows[0]
    if not row.get("is_active", True):
        return None
    try:
        verified = bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("ascii"))
    except (ValueError, TypeError, KeyError, AttributeError):
        verified = False
    if verified:
        profile = _admin_profile(row)
        profile["is_env_admin"] = False
        return profile
    return None


def _admin_profile(row):
    return {key: value for key, value in row.items() if key != "password_hash"}


def _validate_identity(name, username):
    if not name or len(name) > 120:
        raise ValueError("Name is required and must be at most 120 characters.")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", username):
        raise ValueError("Username must be 3–32 characters using letters, numbers, dots, underscores, or hyphens.")


def _table_snapshot(table, columns, order_by):
    """Fetch every result page and an exact count for accurate dashboard data."""
    require_admin()
    requested = [column.strip() for column in columns.split(",")]
    optional = {"is_active", "phone_number"}
    while True:
        try:
            return _snapshot_columns(table, requested, order_by)
        except APIError as error:
            message = " ".join(str(value or "") for value in (
                getattr(error, "message", None), getattr(error, "details", None)
            )).lower()
            missing = next((column for column in requested if column in optional and column.lower() in message), None)
            if not missing:
                raise
            requested.remove(missing)


def _snapshot_columns(table, columns, order_by):
    page_size, offset, rows, total = 1000, 0, [], None
    selection = ",".join(columns)
    while True:
        response = (supabase.table(table).select(selection, count="exact")
                    .order(order_by).range(offset, offset + page_size - 1).execute())
        page = response.data or []
        rows.extend(page)
        total = response.count if response.count is not None else total
        offset += len(page)
        if not page or len(page) < page_size or (total is not None and offset >= total):
            break
    return rows, total if total is not None else len(rows), set(columns)


def dashboard_data():
    require_admin()
    students, student_count, student_columns = _table_snapshot("students", "student_id,name,username,is_active,created_at", "student_id")
    teachers, teacher_count, teacher_columns = _table_snapshot("teachers", "teacher_id,name,username,phone_number,is_active,created_at", "teacher_id")
    subjects, subject_count, _ = _table_snapshot("subjects", "subject_id,subject_code,name,section,teacher_id,created_at", "subject_id")
    attendance, attendance_count, _ = _table_snapshot("attendance_logs", "id,timestamp,subject_id,student_id,is_present", "id")
    try:
        admin_status_supported = admin_accounts()["status_supported"]
    except APIError:
        admin_status_supported = False
    return {
        "students": students,
        "teachers": teachers,
        "subjects": subjects,
        "attendance": attendance,
        "capabilities": {
            "student_status": "is_active" in student_columns,
            "teacher_status": "is_active" in teacher_columns,
            "teacher_phone": "phone_number" in teacher_columns,
            "admin_status": admin_status_supported,
        },
        "counts": {"students": student_count, "teachers": teacher_count,
                   "subjects": subject_count, "attendance": attendance_count},
    }


def admin_accounts():
    """Return credential-free admin rows for the admin account screen."""
    require_admin()
    try:
        response = (supabase.table("admins")
                    .select("admin_id,name,username,is_active,created_at")
                    .order("admin_id").execute())
        return {"rows": response.data or [], "status_supported": True}
    except APIError as error:
        if not _is_missing_column(error, "is_active"):
            raise
        response = (supabase.table("admins")
                    .select("admin_id,name,username,created_at")
                    .order("admin_id").execute())
        return {"rows": response.data or [], "status_supported": False}


def save_admin(admin_id, name, username, password=None, active=True):
    require_admin()
    if not admin_id and not is_env_admin():
        raise PermissionError("Only the administrator defined in the .env file has permission to add new administrator accounts.")
    name, username = name.strip(), username.strip().lower()
    _validate_identity(name, username)
    current_admin = str(st.session_state.get("admin_data", {}).get("admin_id"))
    if active is False and admin_id and str(admin_id) == current_admin:
        raise ValueError("You cannot deactivate the account currently in use.")
    payload = {"name": name, "username": username}
    if active is not None:
        payload["is_active"] = bool(active)
    if password:
        payload["password_hash"] = _hash_password(password)
    elif not admin_id:
        raise ValueError("Set an initial password for a new admin account.")
    query = supabase.table("admins")
    response = (query.update(payload).eq("admin_id", admin_id).select("admin_id").execute()
                if admin_id else query.insert(payload).select("admin_id").execute())
    if not response.data:
        raise ValueError("No admin account was changed.")
    return response.data


def save_student(student_id, name, username=None, password=None, active=True, face_embedding=None, voice_embedding=None):
    require_admin()
    name, username = name.strip(), (username or "").strip().lower()
    if not name or len(name) > 120:
        raise ValueError("Name is required and must be at most 120 characters.")
    payload = {"name": name}
    if active is not None:
        payload["is_active"] = bool(active)
    if face_embedding is not None:
        payload["face_embedding"] = face_embedding
    if voice_embedding is not None:
        payload["voice_embedding"] = voice_embedding
    if username:
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", username):
            raise ValueError("Username must be 3–32 valid characters.")
        if not student_id and not password:
            raise ValueError("Set a password when creating a student login account.")
        if student_id and not password:
            existing = (supabase.table("students").select("password_hash")
                        .eq("student_id", student_id).limit(1).execute().data)
            if not existing or not existing[0].get("password_hash"):
                raise ValueError("Set a password when adding credentials to this student.")
        payload["username"] = username
    elif password:
        raise ValueError("Enter a username when setting a student password.")
    if password:
        payload["password_hash"] = _hash_password(password)
    query = supabase.table("students")
    response = (query.update(payload).eq("student_id", student_id).select("student_id").execute()
                if student_id else query.insert(payload).select("student_id").execute())
    if not response.data:
        raise ValueError("No student record was changed.")
    return response.data


def save_teacher(teacher_id, name, username, password=None, active=True, phone_number=None):
    require_admin()
    name, username = name.strip(), username.strip().lower()
    _validate_identity(name, username)
    supports_phone = phone_number is not None
    phone_number = (phone_number or "").strip()
    if supports_phone and not teacher_id and not phone_number:
        raise ValueError("A phone number is required for a new teacher account.")
    if phone_number and not re.fullmatch(r"\+?[0-9]{8,15}", phone_number):
        raise ValueError("Enter a valid phone number with 8–15 digits.")
    matches = (supabase.table("teachers").select("teacher_id")
               .ilike("username", username).execute().data or [])
    if any(str(row.get("teacher_id")) != str(teacher_id) for row in matches):
        raise ValueError("That teacher username is already in use.")
    payload = {"name": name, "username": username}
    if active is not None:
        payload["is_active"] = bool(active)
    if supports_phone:
        payload["phone_number"] = phone_number or None
    if password:
        payload["password_hash"] = _hash_password(password)
    query = supabase.table("teachers")
    response = (query.update(payload).eq("teacher_id", teacher_id).select("teacher_id").execute()
                if teacher_id else query.insert(payload).select("teacher_id").execute())
    if not response.data:
        raise ValueError("No teacher record was changed.")
    return response.data


def delete_student(student_id):
    require_admin()
    if supabase.table("subject_students").select("subject_id").eq("student_id", student_id).limit(1).execute().data:
        raise ValueError("Remove this student from all subject enrollments before deleting the profile.")
    if supabase.table("attendance_logs").select("id").eq("student_id", student_id).limit(1).execute().data:
        raise ValueError("Students with attendance history cannot be deleted.")
    response = supabase.table("students").delete().eq("student_id", student_id).select("student_id").execute()
    if not response.data:
        raise ValueError("Student was not deleted.")
    return response.data


def delete_teacher(teacher_id):
    require_admin()
    if supabase.table("subjects").select("subject_id").eq("teacher_id", teacher_id).limit(1).execute().data:
        raise ValueError("Reassign or remove this teacher’s subjects before deleting the profile.")
    response = supabase.table("teachers").delete().eq("teacher_id", teacher_id).select("teacher_id").execute()
    if not response.data:
        raise ValueError("Teacher was not deleted.")
    return response.data


def delete_admin(admin_id):
    require_admin()
    if not is_env_admin():
        raise PermissionError("Only the administrator defined in the .env file has permission to delete administrator accounts.")
    if str(admin_id) == "env-admin":
        raise ValueError("The administrator configured in the .env file cannot be deleted.")
    current_admin = str(st.session_state.get("admin_data", {}).get("admin_id"))
    if str(admin_id) == current_admin:
        raise ValueError("You cannot delete the admin account currently in use.")
    response = supabase.table("admins").delete().eq("admin_id", admin_id).select("admin_id").execute()
    if not response.data:
        raise ValueError("Admin account was not deleted.")
    return response.data


def save_subject(subject_id, subject_code, name, section, teacher_id):
    require_admin()
    values = [str(value or "").strip() for value in (subject_code, name, section)]
    if any(not value for value in values) or any(len(value) > limit for value, limit in zip(values, (32, 120, 32))):
        raise ValueError("Subject code, name, and section are required and must be within their length limits.")
    payload = {"subject_code": values[0], "name": values[1], "section": values[2], "teacher_id": teacher_id}
    query = supabase.table("subjects")
    response = (query.update(payload).eq("subject_id", subject_id).select("subject_id").execute()
                if subject_id else query.insert(payload).select("subject_id").execute())
    if not response.data:
        raise ValueError("No subject record was changed.")
    return response.data


def delete_subject(subject_id):
    require_admin()
    # Refuse deletion while enrollments or attendance history exist.
    if supabase.table("subject_students").select("student_id").eq("subject_id", subject_id).limit(1).execute().data:
        raise ValueError("Remove all student enrollments before deleting this subject.")
    if supabase.table("attendance_logs").select("id").eq("subject_id", subject_id).limit(1).execute().data:
        raise ValueError("Subjects with attendance history cannot be deleted.")
    if not supabase.table("subjects").select("subject_id").eq("subject_id", subject_id).limit(1).execute().data:
        raise ValueError("Subject does not exist.")
    response = supabase.table("subjects").delete().eq("subject_id", subject_id).select("subject_id").execute()
    if not response.data:
        raise ValueError("Subject was not deleted.")
    return response.data


def set_enrollment(student_id, subject_id, enrolled):
    require_admin()
    query = supabase.table("subject_students")
    if enrolled:
        existing = query.select("student_id").eq("student_id", student_id).eq("subject_id", subject_id).limit(1).execute().data
        if existing:
            return existing
        response = query.insert({"student_id": student_id, "subject_id": subject_id}).select("student_id").execute()
        if not response.data:
            raise ValueError("Enrollment was not created.")
        return response.data
    existing = query.select("student_id").eq("student_id", student_id).eq("subject_id", subject_id).limit(1).execute().data
    if not existing:
        raise ValueError("Enrollment does not exist.")
    response = query.delete().eq("student_id", student_id).eq("subject_id", subject_id).select("student_id").execute()
    if not response.data:
        raise ValueError("Enrollment was not removed.")
    return response.data


def correct_attendance(record_id, is_present):
    require_admin()
    response = (supabase.table("attendance_logs").update({"is_present": bool(is_present)})
                .eq("id", record_id).select("id").execute())
    if not response.data:
        raise ValueError("Attendance record was not changed.")
    return response.data
