import streamlit as st
from html import escape
import logging
import os
import re
from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
import numpy as np
from src.pipelines.face_pipeline import predict_attendance,get_face_embeddings,train_classifier
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import (
    check_student_username_exists,
    create_student_account,
    get_student_by_id,
    get_student_account_link_status,
    get_student_subjects,
    get_student_attendance,
    link_student_account,
    StudentAccountSchemaError,
    student_login,
    unenroll_student_to_subject,
)

from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card
from src.auth.session_tokens import sync_auth_query_params

from PIL import Image

logger = logging.getLogger(__name__)


def _faceid_failure_hint(error):
    """Give a useful setup hint without rendering credentials or raw URLs."""
    if isinstance(error, RuntimeError) and "Supabase is not configured" in str(error):
        return "Supabase credentials are missing. Add SUPABASE_URL and SUPABASE_KEY to the deployed app's Streamlit Secrets."
    error_name = type(error).__name__
    if error_name in {"ConnectError", "ConnectTimeout", "ReadTimeout", "TimeoutException"}:
        return "The app could not reach Supabase. Check the deployed SUPABASE_URL and Supabase project availability."
    if error_name == "APIError":
        return "Supabase rejected the request. Check the API key, students table permissions/RLS, and schema."
    return f"Technical cause: {error_name}. Check the Streamlit app logs for the full traceback."


def student_dashboard():
    student_data = st.session_state.student_data
    student_id = student_data['student_id']

    # ── Top Bar: Logo + Welcome ──
    c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment='center')

    with c1:
        header_dashboard()

    with c2:
        # Welcome card
        st.markdown(f"""
            <div style="
                display: flex; 
                align-items: center; 
                justify-content: flex-end;
                gap: 12px;
            ">
                <div style="
                    width: 38px; height: 38px;
                    background: linear-gradient(135deg, #2563EB, #4F46E5);
                    border-radius: 12px;
                    display: flex; align-items: center; justify-content: center;
                    color: white; font-weight: 700; font-size: 0.95rem;
                    box-shadow: 0 2px 8px rgba(37,99,235,0.2);
                ">{escape(str(student_data["name"])[0].upper())}</div>
                <div>
                    <div style="font-weight: 700; color: #0F172A; font-size: 0.95rem; line-height: 1.2;">
                        {escape(str(student_data["name"]))}
                    </div>
                    <div style="font-size: 0.75rem; color: #64748B;">Student</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

    # ── Logout ──
    with c3:
        if st.button("Logout", type='secondary', key='loginbackbtn', icon=':material/logout:', use_container_width=True):
            st.session_state['is_logged_in'] = False
            st.session_state['user_role'] = None
            st.session_state['login_type'] = None
            st.session_state.pop('student_data', None)
            st.session_state.pop('student_auth_view', None)
            st.session_state.pop('student_login_password', None)
            st.session_state.pop('student_register_password', None)
            st.session_state.pop('student_register_password_confirm', None)
            st.session_state.pop('student_link_password', None)
            st.session_state.pop('student_link_password_confirm', None)
            st.session_state.pop('student_link_username', None)
            st.session_state.pop('student_account_link_open', None)
            st.session_state.pop('student_account_link_success', None)
            st.query_params.clear()
            st.rerun()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    _student_account_link_dashboard(student_data)

    # ── Section Header + Enroll Button ──
    c1, c2 = st.columns([3, 1])

    with c1:
        st.markdown("""
            <h2 style="margin:0; font-size:1.4rem;">
                📚 Your Enrolled Subjects
            </h2>
        """, unsafe_allow_html=True)

    with c2:
        if st.button("Enroll in Subject", type='primary', use_container_width=True, icon=':material/add:'):
            enroll_dialog()

    st.divider()

    # ── Load Data ──
    with st.spinner("Loading your enrolled subjects.."):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    # ── Calculate Stats ──
    stats_map = {}
    for log in logs:
        sid = log['subject_id']
        if sid not in stats_map:
            stats_map[sid] = {"total":0, "attended": 0}
        stats_map[sid]['total'] += 1
        if log.get('is_present'):
            stats_map[sid]['attended'] += 1

    if not subjects:
        st.markdown("""
            <div style="
                text-align: center;
                padding: 48px 24px;
                background: white;
                border-radius: 16px;
                border: 2px dashed #E2E8F0;
                margin-top: 16px;
            ">
                <div style="font-size: 2.5rem; margin-bottom: 12px;">📭</div>
                <h3 style="color: #0F172A; margin: 0 0 8px 0; font-size: 1.15rem;">No Subjects Yet</h3>
                <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                    Click <b>"Enroll in Subject"</b> above to join your courses.
                </p>
            </div>
        """, unsafe_allow_html=True)

    # ── Subject Cards Grid ──
    cols = st.columns(2)

    for i, sub_node in enumerate(subjects):
        sub = sub_node['subjects']
        sid = sub['subject_id']

        stats = stats_map.get(sid, {"total":0, "attended": 0})
        def unenroll_button():
            if st.button("Unenroll from this course", type='tertiary', use_container_width=True, icon=':material/delete_forever:'):
                unenroll_student_to_subject(student_id,sid)
                st.toast(f"Unenrolled from {sub['name']} successfully")
                st.rerun()

        with cols[i % 2]:
            subject_card(
                name = sub['name'],
                code = sub['subject_code'],
                section = sub['section'],
                stats = [
                    ('📆','Total',stats['total']),
                    ('✅','Attended',stats['attended']),
                ],
                footer_callback=unenroll_button
            )

    footer_dashboard()


def student_screen():
    style_background_dashboard()
    style_base_layout()

    if (
        st.session_state.get("is_logged_in")
        and st.session_state.get("user_role") == "student"
        and st.session_state.get("student_data")
    ):
        try:
            current_student = get_student_by_id(st.session_state.student_data.get("student_id"))
        except Exception:
            st.error("Student account status is temporarily unavailable. Please retry shortly.")
            return
        if not current_student:
            st.session_state["is_logged_in"] = False
            st.session_state["user_role"] = None
            st.session_state.pop("student_data", None)
            st.error("This student account is inactive or unavailable. Contact an administrator.")
            return
        st.session_state.student_data = current_student
        # Clear credential widgets after they have authenticated and are no
        # longer rendered on this dashboard run.
        st.session_state.pop("student_login_password", None)
        st.session_state.pop("student_register_password", None)
        st.session_state.pop("student_register_password_confirm", None)
        st.session_state.pop("student_link_password", None)
        st.session_state.pop("student_link_password_confirm", None)
        student_dashboard()
        return

    if st.session_state.get("is_logged_in"):
        st.error("This account does not have access to the student portal.")
        return

    # ══════════════════════════════════
    # STUDENT LOGIN (FaceID)
    # ══════════════════════════════════

    c1, c2 = st.columns([3, 1], vertical_alignment='center')

    with c1:
        header_dashboard()

    with c2:
        if st.button("Back to Home", type='secondary', key='loginbackbtn', icon=':material/arrow_back:'):
            st.session_state.pop("login_type", None)
            st.session_state.pop("student_auth_view", None)
            st.session_state.pop("student_data", None)
            st.session_state["is_logged_in"] = False
            st.session_state.pop("user_role", None)
            st.query_params.clear()
            st.rerun()

    auth_view = st.session_state.get("student_auth_view", "login")
    if auth_view in {"update_account", "account_updated"}:
        # These were pre-login screens in an older build. Never render them
        # outside the authenticated dashboard.
        st.session_state.pop("student_auth_view", None)
        auth_view = "login"

    if auth_view == "register":
        title = "Create Student Account"
        description = "Set up your account with a password and FaceID. Voice enrollment is optional."
    else:
        title = "Student Portal"
        description = "Sign in with your username and password or use FaceID."

    st.markdown(f"""
        <div style="text-align: center; margin-bottom: 24px; margin-top: 8px;">
            <div style="
                display: inline-flex;
                align-items: center;
                justify-content: center;
                width: 56px; height: 56px;
                background: linear-gradient(135deg, #EFF6FF, #DBEAFE);
                border-radius: 16px;
                margin-bottom: 12px;
            ">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#2563EB" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                    <circle cx="12" cy="7" r="4"></circle>
                </svg>
            </div>
            <h2 style="margin: 0 0 4px 0; font-size: 1.5rem; color: #0F172A;">
                {escape(title)}
            </h2>
            <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                {escape(description)}
            </p>
        </div>
    """, unsafe_allow_html=True)

    if auth_view == "register":
        _student_registration_form()
    else:
        login_method = st.radio(
            "Choose a sign-in method",
            ["Username & Password", "FaceID"],
            horizontal=True,
            key="student_login_method",
        )

        if login_method == "Username & Password":
            with st.form("student_password_login"):
                username = st.text_input("Username")
                password = st.text_input(
                    "Password",
                    type="password",
                    key="student_login_password",
                )
                submitted = st.form_submit_button(
                    "Login",
                    type="primary",
                    use_container_width=True,
                    icon=":material/login:",
                )

            if submitted:
                try:
                    student = student_login(username, password)
                except Exception:
                    st.error("Student sign-in is temporarily unavailable. Please try again later.")
                else:
                    if student:
                        _start_student_session(student)
                    else:
                        st.error("Invalid username or password.")

        else:
            photo_source = st.camera_input("Position your face in the center")
            if photo_source:
                try:
                    image = np.array(Image.open(photo_source).convert("RGB"))
                    with st.spinner("Verifying your FaceID…"):
                        detected, _, num_faces = predict_attendance(image)
                except Exception as error:
                    logger.exception("FaceID verification failed")
                    st.error("FaceID verification is temporarily unavailable. Try username and password.")
                    st.caption(_faceid_failure_hint(error))
                    detected, num_faces = {}, -1

                if num_faces < 0:
                    pass
                elif num_faces == 0:
                    st.warning("No face was detected. Try again with your face clearly visible.")
                elif num_faces > 1:
                    st.warning("More than one face was detected. Please capture only yourself.")
                elif len(detected) != 1:
                    st.error("FaceID could not verify your account. Try again or use username and password.")
                else:
                    student_id = next(iter(detected))
                    try:
                        student = get_student_by_id(student_id)
                    except Exception as error:
                        logger.exception("FaceID matched a student, but the student profile could not be loaded")
                        student = None
                        st.caption(_faceid_failure_hint(error))
                    if student:
                        _start_student_session(student)
                    else:
                        st.error("FaceID could not verify your account. Try again or use username and password.")

        st.divider()
        if st.button(
            "Register New Account",
            type="secondary",
            use_container_width=True,
            icon=":material/person_add:",
            key="student_open_registration",
        ):
            st.session_state.student_auth_view = "register"
            st.rerun()

    footer_dashboard()


def _student_password_is_valid(password):
    return (
        len(password) >= 10
        and len(password.encode("utf-8")) <= 72
        and any(character.isalpha() for character in password)
        and any(character.isdigit() for character in password)
    )


def _student_account_link_dashboard(student_data):
    """Render linking controls only inside an authenticated student dashboard."""
    if (
        not st.session_state.get("is_logged_in")
        or st.session_state.get("user_role") != "student"
        or not student_data
    ):
        return

    # This ID comes from the server-side authenticated profile, populated only
    # by the login flow or a valid signed session restoration in app.py.
    student_id = student_data.get("student_id")
    try:
        status = get_student_account_link_status(student_id)
    except StudentAccountSchemaError:
        logger.exception("Student account-link columns are unavailable in Supabase")
        st.error(_student_account_migration_message())
        return
    except Exception as error:
        logger.exception("Failed to load authenticated student account settings")
        st.error("We couldn't load your account settings. Please retry shortly or contact your administrator.")
        _show_account_error_detail(error)
        return

    if st.session_state.pop("student_account_link_success", False):
        st.success("Your username and password were added to this student account.")

    if not status:
        st.warning("We couldn't find the student profile for this session. Please sign out and sign in again.")
        return
    if status["has_credentials"]:
        st.session_state.pop("student_account_link_open", None)
        return

    st.markdown("### Account login")
    st.caption("Add a username and password to this existing student account.")
    if not st.session_state.get("student_account_link_open"):
        if st.button(
            "Update Account",
            type="secondary",
            icon=":material/manage_accounts:",
            key="student_open_account_update",
        ):
            st.session_state.student_account_link_open = True
            st.rerun()
        return

    with st.form("student_account_link_form"):
        username = st.text_input(
            "Username",
            key="student_link_username",
            help="3–32 characters: letters, numbers, dots, underscores, or hyphens.",
        )
        password = st.text_input(
            "Password", type="password", key="student_link_password",
            help="At least 10 characters with one letter and one number.",
        )
        confirm_password = st.text_input(
            "Confirm password", type="password", key="student_link_password_confirm"
        )
        submitted = st.form_submit_button(
            "Save Login Credentials", type="primary", use_container_width=True
        )

    if submitted:
        clean_username = username.strip().lower()
        if not clean_username or not password or not confirm_password:
            st.error("Enter a username, password, and password confirmation.")
            return
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", clean_username):
            st.error("Username must be 3–32 characters and use only letters, numbers, dots, underscores, or hyphens.")
            return
        if not _student_password_is_valid(password):
            st.error("Password must be at least 10 characters, include a letter and a number, and be at most 72 UTF-8 bytes.")
            return
        if password != confirm_password:
            st.error("The passwords do not match.")
            return

        # Recheck eligibility immediately before the conditional update. The
        # database update also requires both credential columns to remain NULL.
        try:
            current = get_student_account_link_status(student_id)
            if not current or current["has_credentials"]:
                st.session_state.pop("student_account_link_open", None)
                st.error("This account already has login credentials.")
                return
            if check_student_username_exists(clean_username):
                st.error("That username is already in use, including capitalization differences. Choose another.")
                return
            linked_student = link_student_account(student_id, clean_username, password)
        except StudentAccountSchemaError:
            logger.exception("Student account-link update requires the Supabase auth migration")
            st.error(_student_account_migration_message())
            return
        except Exception as error:
            logger.exception("Failed to link credentials to the authenticated student record")
            st.error("We couldn't save your login credentials. Please retry or contact your administrator.")
            _show_account_error_detail(error)
            return

        if not linked_student:
            st.session_state.pop("student_account_link_open", None)
            st.error("This account was linked in another request. Refresh the dashboard to continue.")
            return

        st.session_state.pop("student_account_link_open", None)
        st.session_state.student_account_link_success = True
        st.rerun()

    if st.button("Cancel", type="tertiary", key="student_cancel_account_update"):
        st.session_state.pop("student_account_link_open", None)
        st.rerun()


def _student_account_migration_message():
    return (
        "Student username/password setup isn't enabled in the database yet. "
        "Ask an administrator to apply `migrations/20261024_student_auth.sql` "
        "in the Supabase SQL Editor. No database changes were made by this app."
    )


def _is_development_mode():
    environment = os.getenv("APP_ENV", "")
    if not environment:
        try:
            environment = st.secrets.get("APP_ENV", "")
        except Exception:
            environment = ""
    return str(environment).strip().lower() in {"development", "dev", "local"}


def _show_account_error_detail(error=None):
    if not _is_development_mode():
        return
    if error is None:
        st.caption("Development detail: inspect the server log for the database error code and traceback.")
        return
    code = getattr(error, "code", None)
    detail = f"{type(error).__name__}" + (f" (code {code})" if code else "")
    st.caption(f"Development detail: {detail}. See the server log for the traceback.")


def _start_student_session(student):
    st.session_state["is_logged_in"] = True
    st.session_state["user_role"] = "student"
    st.session_state["login_type"] = "student"
    st.session_state["student_data"] = student
    st.session_state.pop("student_auth_view", None)
    sync_auth_query_params("student", student["student_id"])
    st.rerun()


def _student_registration_form():
    with st.container(border=True):
        name = st.text_input("Full name", key="student_register_name")
        username = st.text_input(
            "Username",
            key="student_register_username",
            help="3–32 characters: letters, numbers, dots, underscores, or hyphens.",
        )
        password = st.text_input(
            "Password",
            type="password",
            key="student_register_password",
            help="Use at least 10 characters with at least one letter and one number.",
        )
        confirm_password = st.text_input(
            "Confirm password",
            type="password",
            key="student_register_password_confirm",
        )
        face_photo = st.camera_input("Capture your face for FaceID enrollment", key="student_register_face")
        st.caption("Voice enrollment is optional and remains available for voice attendance.")
        audio_data = st.audio_input(
            'Optional: record a short phrase such as “I am present.”',
            key="student_register_voice",
        )

        create_account = st.button(
            "Create Account",
            type="primary",
            use_container_width=True,
            icon=":material/person_add:",
            key="student_create_account",
        )

        if create_account:
            clean_name = name.strip()
            clean_username = username.strip().lower()
            if not clean_name or not clean_username or not password or not confirm_password:
                st.error("Complete your name, username, password, and password confirmation.")
                return
            if len(clean_name) > 120:
                st.error("Please use a name shorter than 120 characters.")
                return
            if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", clean_username):
                st.error("Username must be 3–32 characters and use only letters, numbers, dots, underscores, or hyphens.")
                return
            if not _student_password_is_valid(password):
                st.error("Password must be at least 10 characters, include a letter and a number, and be at most 72 UTF-8 bytes.")
                return
            if password != confirm_password:
                st.error("The passwords do not match.")
                return
            if not face_photo:
                st.error("Capture a face photo to enroll FaceID.")
                return

            try:
                if check_student_username_exists(clean_username):
                    st.error("That username is unavailable. Choose another one.")
                    return
            except Exception:
                st.error("Could not check username availability. Please try again later.")
                return

            with st.spinner("Creating your account…"):
                try:
                    image = np.array(Image.open(face_photo).convert("RGB"))
                    embeddings = get_face_embeddings(image)
                except Exception:
                    st.error("FaceID enrollment failed. Try a clear, well-lit photo and try again.")
                    return
                if len(embeddings) != 1:
                    st.error("FaceID enrollment requires exactly one clearly visible face.")
                    return

                voice_embedding = None
                if audio_data is not None:
                    voice_embedding = get_voice_embedding(audio_data.getvalue())
                    if voice_embedding is None:
                        st.warning("Voice enrollment did not complete. You can still create your account without it.")

                try:
                    student = create_student_account(
                        clean_name,
                        clean_username,
                        password,
                        embeddings[0].tolist(),
                        voice_embedding,
                    )
                except Exception:
                    try:
                        username_taken = check_student_username_exists(clean_username)
                    except Exception:
                        username_taken = False
                    if username_taken:
                        st.error("That username is unavailable. Choose another one.")
                    else:
                        st.error("Account creation failed. Confirm the student-auth database migration is applied, then try again.")
                    return

                if not student:
                    st.error("Account creation failed. Please try again.")
                    return

                try:
                    # The cached classifier must be rebuilt after adding this face.
                    model_ready = train_classifier()
                except Exception:
                    model_ready = False
                if not model_ready:
                    st.warning("Your account was created, but the FaceID model could not refresh. You can still sign in with your password.")

            st.toast(f"Welcome, {clean_name}!")
            _start_student_session(student)

    if st.button("Back to Student Login", type="tertiary", use_container_width=True):
        st.session_state.student_auth_view = "login"
        st.rerun()
