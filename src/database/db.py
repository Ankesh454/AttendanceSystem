from src.database.config import supabase
import bcrypt
import re
import hmac
from postgrest.exceptions import APIError
import streamlit as st


class StudentAccountSchemaError(RuntimeError):
    """The student-auth columns have not been installed in Supabase."""


class TeacherAccountSchemaError(RuntimeError):
    """A required teacher registration column is missing from Supabase."""


def _is_missing_column(error, column):
    message = " ".join(str(value or "") for value in (
        getattr(error, "message", None), getattr(error, "details", None)
    )).lower()
    return getattr(error, "code", None) in {"42703", "PGRST204"} and column.lower() in message


def _raise_if_student_auth_schema_missing(error):
    message = " ".join(
        str(value or "")
        for value in (getattr(error, "message", None), getattr(error, "details", None))
    ).lower()
    missing_auth_column = any(
        column in message for column in ("username", "password_hash")
    )
    if getattr(error, "code", None) in {"42703", "PGRST204"} and missing_auth_column:
        raise StudentAccountSchemaError(
            "Student credential columns are missing. Apply "
            "migrations/20261024_student_auth.sql in Supabase."
        ) from error


def hash_pass(password):
    return bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode()

def check_pass(password,hashed):
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except (AttributeError, TypeError, ValueError):
        return False

def check_teacher_exists(username):
    # Username is case-insensitive in registration, login, and the unique index.
    response = supabase.table("teachers").select("username").ilike("username", username.strip().lower()).execute()
    return len(response.data) > 0

def create_teacher(username, password, name, phone_number, return_phone_status=False):

    username = username.strip().lower()
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", username):
        raise ValueError("Teacher username must be 3–32 valid characters.")
    if len(password) < 10 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValueError("Teacher password must be at least 10 characters with a letter and number.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Teacher password must not exceed 72 UTF-8 bytes.")

    data = {
        "username": username,
        "password_hash": hash_pass(password),
        "name": name,
        "phone_number": phone_number}

    try:
        response = supabase.table("teachers").insert(data).execute()
    except APIError as error:
        message = " ".join(str(value or "") for value in (
            getattr(error, "message", None), getattr(error, "details", None)
        )).lower()
        if getattr(error, "code", None) in {"42703", "PGRST204"} and "phone_number" in message:
            # Keep account creation available on databases that have not yet
            # received the optional phone recovery column. Never pretend the
            # phone was stored: the caller receives an explicit status.
            fallback_data = {key: value for key, value in data.items() if key != "phone_number"}
            response = supabase.table("teachers").insert(fallback_data).execute()
            return (response.data, False) if return_phone_status else response.data
        raise
    return (response.data, True) if return_phone_status else response.data

def teacher_login(username,password):
    response = supabase.table("teachers").select("*").ilike("username",username.strip().lower()).execute()
    if response.data:
        teacher = response.data[0]
        stored_hash = teacher.get("password_hash") or teacher.get("password", "")
        if teacher.get("is_active", True) and check_pass(password, stored_hash):
            return _teacher_profile(teacher)
    return None


def get_all_students():
    # The face classifier needs only labels and face vectors, not account data.
    response = supabase.table("students").select("student_id,face_embedding").execute()
    return response.data

def get_student_by_id(student_id):
    try:
        response = supabase.table("students").select("student_id,name,is_active").eq("student_id", student_id).execute()
    except APIError as error:
        if not _is_missing_column(error, "is_active"):
            raise
        response = supabase.table("students").select("student_id,name").eq("student_id", student_id).execute()
    if response.data:
        if not response.data[0].get("is_active", True):
            return None
        return _student_profile(response.data[0])
    return None


def get_student_account_link_status(student_id):
    """Return only the account-link eligibility and display name for a student."""
    try:
        response = (
            supabase.table("students")
            .select("student_id,name,username,password_hash")
            .eq("student_id", student_id)
            .limit(1)
            .execute()
        )
    except APIError as error:
        _raise_if_student_auth_schema_missing(error)
        raise
    if not response.data:
        return None
    student = response.data[0]
    return {
        "student_id": student["student_id"],
        "name": student.get("name"),
        "has_credentials": bool(student.get("username") or student.get("password_hash")),
    }


def link_student_account(student_id, username, password):
    """Atomically link credentials to an eligible existing student row.

    The conditional update makes concurrent link attempts one-time. The unique
    lower(username) index remains the authority for username collisions.
    """
    normalized_username = username.strip().lower()
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", normalized_username):
        raise ValueError("Student usernames must be 3–32 valid characters.")
    if (
        len(password) < 10
        or not any(character.isalpha() for character in password)
        or not any(character.isdigit() for character in password)
    ):
        raise ValueError("Student passwords must be at least 10 characters with a letter and number.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Student passwords must not exceed 72 UTF-8 bytes.")

    # Hash before making the database call; plaintext is never sent to Supabase.
    password_hash = hash_pass(password)
    try:
        response = (
            supabase.table("students")
            .update({"username": normalized_username, "password_hash": password_hash})
            .eq("student_id", student_id)
            .is_("username", "null")
            .is_("password_hash", "null")
            .execute()
        )
    except APIError as error:
        _raise_if_student_auth_schema_missing(error)
        raise
    return _student_profile(response.data[0]) if response.data else None

def get_teacher_by_id(teacher_id):
    response = supabase.table("teachers").select("*").eq("teacher_id", teacher_id).execute()
    if response.data:
        if not response.data[0].get("is_active", True):
            return None
        return _teacher_profile(response.data[0])
    return None


def _teacher_profile(teacher):
    return {key: value for key, value in teacher.items() if key not in {"password", "password_hash"}}

def create_student(new_name, face_embedding=None, voice_embedding=None):
    data = {'name': new_name, 'face_embedding': face_embedding, 'voice_embedding': voice_embedding}
    response = supabase.table("students").insert(data).execute()
    return response.data


def _student_profile(student):
    """Return fields needed by the app without credentials or biometrics."""
    return {
        key: value
        for key, value in student.items()
        if key not in {"password_hash", "face_embedding", "voice_embedding"}
    }


def check_student_username_exists(username):
    normalized_username = username.strip().lower()
    response = (
        supabase.table("students")
        .select("student_id")
        .eq("username", normalized_username)
        .execute()
    )
    return bool(response.data)


def create_student_account(
    name,
    username,
    password,
    face_embedding,
    voice_embedding=None,
):
    """Insert a student login profile and return a session-safe record."""
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Student passwords must not exceed 72 UTF-8 bytes.")
    normalized_username = username.strip().lower()
    data = {
        "name": name.strip(),
        "username": normalized_username,
        "password_hash": hash_pass(password),
        "face_embedding": face_embedding,
        "voice_embedding": voice_embedding,
    }
    response = supabase.table("students").insert(data).execute()
    if not response.data:
        return None
    return _student_profile(response.data[0])


def student_login(username, password):
    """Authenticate with a case-insensitive username and bcrypt password."""
    normalized_username = username.strip().lower()
    try:
        response = (
            supabase.table("students")
            .select("student_id,name,password_hash,is_active")
            .eq("username", normalized_username)
            .execute()
        )
    except APIError as error:
        if not _is_missing_column(error, "is_active"):
            raise
        response = (supabase.table("students").select("student_id,name,password_hash")
                    .eq("username", normalized_username).execute())
    if not response.data:
        return None

    student = response.data[0]
    password_hash = student.get("password_hash")
    if student.get("is_active", True) and password_hash and check_pass(password, password_hash):
        return _student_profile(student)
    return None

def create_subject(subject_code,name,section,teacher_id):
    if not (
        st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "teacher"
        and str((st.session_state.get("teacher_data") or {}).get("teacher_id")) == str(teacher_id)
    ):
        raise PermissionError("Only the authenticated teacher may create their subjects.")
    _require_active_teacher(teacher_id)
    data = {"subject_code": subject_code, "name": name, "section": section, "teacher_id": teacher_id}
    response = supabase.table("subjects").insert(data).execute()
    return response.data

def get_teacher_subjects(teacher_id):
    _require_active_teacher(teacher_id)
    response = supabase.table("subjects").select("*, subject_students(count), attendance_logs(timestamp)").eq("teacher_id", teacher_id).execute()
    subjects = response.data

    for sub in subjects:
        sub['total_students'] = sub.get("subject_students",[{}])[0].get('count',0) if sub.get('subject_students') else 0
        attendance = sub.get('attendance_logs',[])
        unique_sessions = len(set(log['timestamp'] for log in attendance))
        sub['total_classes'] = unique_sessions

        sub.pop('subject_students',None)
        sub.pop('attendance_logs',None)

    return subjects

def enroll_student_to_subject(student_id,subject_id):
    if not (
        st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "student"
        and str((st.session_state.get("student_data") or {}).get("student_id")) == str(student_id)
    ):
        raise PermissionError("Only the authenticated student may enroll their account.")
    existing = (
        supabase.table("subject_students").select("student_id")
        .eq("student_id", student_id).eq("subject_id", subject_id).limit(1).execute()
    )
    if existing.data:
        return existing.data
    data = {'student_id': student_id, 'subject_id': subject_id}
    response = supabase.table("subject_students").insert(data).execute()
    return response.data

def unenroll_student_to_subject(student_id,subject_id):
    if not (
        st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "student"
        and str((st.session_state.get("student_data") or {}).get("student_id")) == str(student_id)
    ):
        raise PermissionError("Only the authenticated student may change their enrollments.")
    response = supabase.table("subject_students").delete().eq('student_id',student_id).eq('subject_id',subject_id).execute()
    return response.data


def get_student_subjects(student_id):
    response = supabase.table("subject_students").select('*, subjects(*)').eq("student_id",student_id).execute()
    return response.data

def get_student_attendance(student_id):
    response = supabase.table("attendance_logs").select('*, subjects(*)').eq("student_id",student_id).execute()
    return response.data


def create_attendance(logs):
    teacher = st.session_state.get("teacher_data") or {}
    if not (st.session_state.get("is_logged_in") and st.session_state.get("user_role") == "teacher" and teacher.get("teacher_id")):
        raise PermissionError("Authenticated teacher access is required to mark attendance.")
    _require_active_teacher(teacher["teacher_id"])
    rows = logs if isinstance(logs, list) else [logs]
    accepted = []
    for log in rows:
        subject_id, student_id = log.get("subject_id"), log.get("student_id")
        subject = supabase.table("subjects").select("subject_id,teacher_id").eq("subject_id", subject_id).limit(1).execute().data
        if not subject or str(subject[0].get("teacher_id")) != str(teacher["teacher_id"]):
            raise PermissionError("Attendance can only be marked for the teacher's assigned subjects.")
        enrollment = (supabase.table("subject_students").select("student_id")
                      .eq("subject_id", subject_id).eq("student_id", student_id).limit(1).execute().data)
        if not enrollment:
            raise ValueError("Attendance can only be recorded for students enrolled in the subject.")
        try:
            student = (supabase.table("students").select("student_id,is_active")
                       .eq("student_id", student_id).limit(1).execute().data)
        except APIError as error:
            if not _is_missing_column(error, "is_active"):
                raise
            student = (supabase.table("students").select("student_id")
                       .eq("student_id", student_id).limit(1).execute().data)
        if not student or not student[0].get("is_active", True):
            raise ValueError("Attendance cannot be recorded for an inactive student account.")
        duplicate = (supabase.table("attendance_logs").select("id").eq("subject_id", subject_id)
                    .eq("student_id", student_id).eq("timestamp", log.get("timestamp")).limit(1).execute().data)
        if not duplicate:
            accepted.append(log)
    if not accepted:
        return []
    response = supabase.table("attendance_logs").insert(accepted).execute()
    return response.data

def get_attendance_for_teacher(teacher_id):
    _require_active_teacher(teacher_id)
    response = supabase.table("attendance_logs").select("*, subjects!inner(*)").eq("subjects.teacher_id",teacher_id).execute()
    return response.data


def _require_active_teacher(teacher_id):
    if not (
        st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "teacher"
        and str((st.session_state.get("teacher_data") or {}).get("teacher_id")) == str(teacher_id)
    ):
        raise PermissionError("Authenticated teacher access is required.")
    try:
        row = (supabase.table("teachers").select("teacher_id,is_active")
               .eq("teacher_id", teacher_id).limit(1).execute().data)
    except APIError as error:
        if not _is_missing_column(error, "is_active"):
            raise
        row = (supabase.table("teachers").select("teacher_id")
               .eq("teacher_id", teacher_id).limit(1).execute().data)
    if not row or not row[0].get("is_active", True):
        raise PermissionError("This teacher account is inactive.")



def get_teacher_by_phone(phone_number):
    try:
        response = (supabase.table("teachers")
                    .select("teacher_id,name,username,phone_number,is_active")
                    .eq("phone_number", phone_number).execute())
    except APIError as error:
        if not _is_missing_column(error, "is_active"):
            raise
        response = (supabase.table("teachers")
                    .select("teacher_id,name,username,phone_number")
                    .eq("phone_number", phone_number).execute())

    if response.data and response.data[0].get("is_active", True):
        return response.data[0]

    return None


def update_teacher_password(teacher_id, new_password):

    if len(new_password) < 10 or not any(c.isalpha() for c in new_password) or not any(c.isdigit() for c in new_password):
        raise ValueError("Teacher password must be at least 10 characters with a letter and number.")
    if len(new_password.encode("utf-8")) > 72:
        raise ValueError("Teacher password must not exceed 72 UTF-8 bytes.")

    response = (
        supabase
        .table("teachers")
        .update({
            "password_hash": hash_pass(new_password)
        })
        .eq("teacher_id", teacher_id)
        .execute()
    )

    return response.data
