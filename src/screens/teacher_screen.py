import streamlit as st
from html import escape
from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.components.subject_card import subject_card

from src.database.db import (
    check_teacher_exists,
    create_teacher,
    TeacherAccountSchemaError,
    teacher_login,
    get_teacher_subjects,
    get_attendance_for_teacher,
    get_teacher_by_phone,
    get_teacher_by_id,
    update_teacher_password
)
from src.utils.sms_service import send_otp
from src.components.dialog_create_subjects import create_subject_dialog
from src.components.dialog_share_subjects import share_subject_dialog
from src.components.dialog_add_photo import add_photos_dialog
from src.components.dialog_attendance_record import attendance_result_dialog

from src.pipelines.face_pipeline import predict_attendance
from src.database.config import supabase
from src.database.config import get_secret

from datetime import datetime
import time
import hmac
import re

import numpy as np
import pandas as pd

from src.components.dialog_voice_attendance import voice_attendance_dialog

from src.auth.auth import require_role
from src.auth.session_tokens import sync_auth_query_params


def teacher_screen():

    style_background_dashboard()
    style_base_layout()
    # Already logged-in teacher

    if (
        st.session_state.get('is_logged_in')
        and st.session_state.get('user_role') == 'teacher'
        and "teacher_data" in st.session_state
    ):
        try:
            current_teacher = get_teacher_by_id(st.session_state.teacher_data.get("teacher_id"))
        except Exception:
            st.error("Teacher account status is temporarily unavailable. Please retry shortly.")
            return
        if not current_teacher:
            st.session_state["is_logged_in"] = False
            st.session_state["user_role"] = None
            st.session_state.pop("teacher_data", None)
            st.error("This teacher account is inactive. Contact an administrator.")
            return
        st.session_state.teacher_data = current_teacher
        teacher_dashboard()
        return
    # Teacher Registration
    if (
        'teacher_login_type' not in st.session_state
        or st.session_state.teacher_login_type == 'login'
    ):
        teacher_screen_login()

    elif st.session_state.teacher_login_type == 'register':
        teacher_screen_register()

    elif st.session_state.teacher_login_type == 'forgot_password':
        forgot_password()


def teacher_dashboard():

    teacher_data = st.session_state.teacher_data

    # ── Top Bar: Logo + Welcome ──
    c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment='center')

    with c1:
        header_dashboard()

    with c2:
        st.markdown(f"""
            <div style="
                display: flex; 
                align-items: center; 
                justify-content: flex-end;
                gap: 12px;
            ">
                <div style="
                    width: 38px; height: 38px;
                    background: linear-gradient(135deg, #4F46E5, #7C3AED);
                    border-radius: 12px;
                    display: flex; align-items: center; justify-content: center;
                    color: white; font-weight: 700; font-size: 0.95rem;
                    box-shadow: 0 2px 8px rgba(79,70,229,0.2);
                ">{escape(str(teacher_data["name"])[0].upper())}</div>
                <div>
                    <div style="font-weight: 700; color: #0F172A; font-size: 0.95rem; line-height: 1.2;">
                        {escape(str(teacher_data["name"]))}
                    </div>
                    <div style="font-size: 0.75rem; color: #64748B;">Teacher</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

    # ── Logout ──
    with c3:
        if st.button("Logout", type='secondary', key='loginbackbtn', icon=':material/logout:', use_container_width=True):
            st.session_state['is_logged_in'] = False
            st.session_state['user_role'] = None
            st.session_state['login_type'] = None
            st.session_state.pop('teacher_data', None)
            st.query_params.clear()
            st.rerun()

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    # ══════════════════════════════════
    # TAB NAVIGATION
    # ══════════════════════════════════

    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = 'take_attendance'

    # Custom tab bar styles
    st.markdown("""
        <style>
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #2563EB, #1D4ED8) !important;
            color: #FFFFFF !important;
            box-shadow: 0 2px 10px rgba(37,99,235,0.25) !important;
        }
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-primary"] *,
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"] {
            color: #FFFFFF !important;
        }
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-tertiary"] {
            background: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            color: #475569 !important;
            box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
        }
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-tertiary"] *,
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-tertiary"] [data-testid="stIconMaterial"] {
            color: #475569 !important;
        }
        .st-key-teacher_tab_nav button[data-testid="stBaseButton-tertiary"]:hover {
            background: #F8FAFC !important;
            border-color: #CBD5E1 !important;
        }
        </style>
    """, unsafe_allow_html=True)

    with st.container(key="teacher_tab_nav"):
        tab1, tab2, tab3 = st.columns(3)

        with tab1:
            type1 = ("primary" if st.session_state.current_teacher_tab == 'take_attendance' else 'tertiary')
            if st.button('Take Attendance', use_container_width=True, type=type1, icon=':material/photo_camera:'):
                st.session_state.current_teacher_tab = 'take_attendance'
                st.rerun()

        with tab2:
            type2 = ("primary" if st.session_state.current_teacher_tab == 'manage_subjects'else 'tertiary')
            if st.button('Manage Subjects', use_container_width=True, type=type2, icon=':material/menu_book:'):
                st.session_state.current_teacher_tab = 'manage_subjects'
                st.rerun()

        with tab3:
            type3 = ("primary" if st.session_state.current_teacher_tab == 'attendance_records'else 'tertiary')
            if st.button('Attendance Records', use_container_width=True, type=type3, icon=':material/assignment:'):
                st.session_state.current_teacher_tab = 'attendance_records'
                st.rerun()

    st.divider()

    if st.session_state.current_teacher_tab == "take_attendance":
        teacher_tab_take_attendance()

    if st.session_state.current_teacher_tab == "manage_subjects":
        teacher_tab_manage_subjects()

    if st.session_state.current_teacher_tab == "attendance_records":
        teacher_tab_attendance_records()

    footer_dashboard()


def teacher_tab_take_attendance():

    teacher_id = st.session_state.teacher_data['teacher_id']

    st.markdown("""
        <h2 style="margin:0 0 4px 0; font-size:1.35rem;">
            📸 Take Attendance
        </h2>
        <p style="color: #64748B; font-size: 0.85rem; margin: 0 0 16px 0;">
            Capture classroom photos and let AI identify students
        </p>
    """, unsafe_allow_html=True)

    if 'attendance_images' not in st.session_state:
        st.session_state.attendance_images = []

    subjects = get_teacher_subjects(teacher_id)

    if not subjects:
        st.warning("You haven't created any subject yet! Please create one 😊")
        return

    subject_options = {f"{s['name']} - {s['subject_code']}": s['subject_id'] for s in subjects}

    col1, col2 = st.columns([3, 1],vertical_alignment='bottom')

    with col1:
        selected_subject_label = st.selectbox('Select Subject',options=list(subject_options.keys()))

    with col2:
        if st.button("Add Photos",type='primary',icon=':material/add_a_photo:',use_container_width=True):
            add_photos_dialog()

    selected_subject_id = subject_options[selected_subject_label]

    st.divider()

    if st.session_state.attendance_images:
        st.markdown("""
            <h3 style="margin: 0 0 12px 0; font-size: 1.05rem; color: #0F172A;">
                🖼️ Captured Photos
            </h3>
        """, unsafe_allow_html=True)

        gallery_cols = st.columns(4)

        for idx, img in enumerate(st.session_state.attendance_images):
            with gallery_cols[idx % 4]:
                st.image(img, use_container_width=True, caption=f"Photo {idx+1}")

    has_photos = bool(st.session_state.attendance_images)

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Clear all photos",use_container_width=True,type='tertiary',icon=":material/delete:",disabled=not has_photos):
            st.session_state.attendance_images = []
            st.rerun()

    with c2:
        has_photos = bool(st.session_state.attendance_images)

        if st.button("Run Face Analysis",use_container_width=True,type='secondary',icon=":material/face_retouching_natural:",disabled=not has_photos):
            with st.spinner("Deep Scanning Photos..."):
                all_detected_ids = {}

                for idx, img in enumerate(st.session_state.attendance_images):
                    img_np = np.array(img.convert('RGB'))

                    detected, _, _ = predict_attendance(img_np)

                    if detected:
                        for sid in detected.keys():
                            student_id = int(sid)

                            all_detected_ids.setdefault(student_id,[]).append(f"Photo {idx+1}")

                enrolled_res = (supabase.table('subject_students').select("*, students(*)").eq('subject_id',selected_subject_id).execute())
                enrolled_students = [
                    row for row in (enrolled_res.data or [])
                    if row.get("students") and row["students"].get("is_active", True)
                ]

                if not enrolled_students:
                    st.warning("No student enrolled in this course")
                else:
                    results = []
                    attendance_to_log = []

                    current_timestamp = (datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))

                    for node in enrolled_students:
                        student = node["students"]

                        sources = all_detected_ids.get(int(student['student_id']),[])

                        is_present = len(sources) > 0

                        results.append({
                            "Name": student['name'],
                            "ID": student['student_id'],
                            "Source": (
                                ", ".join(sources)
                                if is_present else "-"
                            ),
                            "Status": (
                                "✅ Present"
                                if is_present else "❌ Absent"
                            )

                        })

                        attendance_to_log.append({
                            'student_id':student['student_id'],
                            'subject_id':selected_subject_id,
                            'timestamp':current_timestamp,
                            'is_present':bool(is_present)
                        })
                    attendance_result_dialog(pd.DataFrame(results),attendance_to_log)

    with c3:
        if st.button("Use Voice Attendance",type='primary',use_container_width=True,icon=":material/mic:"):
            voice_attendance_dialog(selected_subject_id)


def teacher_tab_manage_subjects():

    teacher_id = st.session_state.teacher_data['teacher_id']

    col1, col2 = st.columns([3, 1])

    with col1:
        st.markdown("""
            <h2 style="margin:0 0 4px 0; font-size:1.35rem;">
                📘 Manage Subjects
            </h2>
            <p style="color: #64748B; font-size: 0.85rem; margin: 0 0 8px 0;">
                Create, view, and share your course subjects
            </p>
        """, unsafe_allow_html=True)

    with col2:
        if st.button('Create New Subject', use_container_width=True, type='primary', icon=':material/add:'):
            create_subject_dialog(teacher_id)

    st.divider()

    subjects = get_teacher_subjects(teacher_id)

    if subjects:
        for sub in subjects:
            stats = [
                ("👥","Students",sub['total_students']),
                ("🕰️","Classes",sub['total_classes'])
            ]

            def share_btn():
                if st.button(f"Share Code: {sub['name']}",key=f"share_{sub['subject_code']}",icon=":material/share:",use_container_width=True):
                    share_subject_dialog(sub['name'],sub['subject_code'])

            subject_card(
                name=sub['name'],
                code=sub['subject_code'],
                section=sub['section'],
                stats=stats,
                footer_callback=share_btn
            )

    else:
        st.markdown("""
            <div style="
                text-align: center;
                padding: 48px 24px;
                background: white;
                border-radius: 16px;
                border: 2px dashed #E2E8F0;
                margin-top: 8px;
            ">
                <div style="font-size: 2.5rem; margin-bottom: 12px;">📚</div>
                <h3 style="color: #0F172A; margin: 0 0 8px 0; font-size: 1.15rem;">No Subjects Yet</h3>
                <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                    Click <b>"Create New Subject"</b> to add your first course.
                </p>
            </div>
        """, unsafe_allow_html=True)


def teacher_tab_attendance_records():

    st.markdown("""
        <h2 style="margin:0 0 4px 0; font-size:1.35rem;">
            📊 Attendance Records
        </h2>
        <p style="color: #64748B; font-size: 0.85rem; margin: 0 0 16px 0;">
            Review and track all attendance sessions
        </p>
    """, unsafe_allow_html=True)

    teacher_id = st.session_state.teacher_data['teacher_id']

    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.markdown("""
            <div style="
                text-align: center;
                padding: 48px 24px;
                background: white;
                border-radius: 16px;
                border: 2px dashed #E2E8F0;
                margin-top: 8px;
            ">
                <div style="font-size: 2.5rem; margin-bottom: 12px;">📋</div>
                <h3 style="color: #0F172A; margin: 0 0 8px 0; font-size: 1.15rem;">No Records Yet</h3>
                <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                    Take attendance to see records here.
                </p>
            </div>
        """, unsafe_allow_html=True)
        return


    data = []

    for r in records:
        timestamp = r.get('timestamp')

        data.append({
            "ts_group":
                timestamp.split(".")[0]
                if timestamp
                else None,

            "Time":
                datetime.fromisoformat(timestamp)
                .strftime("%Y-%m-%d %I:%M %p")
                if timestamp
                else "N'A",

            "Subject":
                r["subjects"]["name"],

            "Subject Code":
                r["subjects"]["subject_code"],

            "is_present":
                bool(r.get("is_present", False))

        })
    df = pd.DataFrame(data)

    summary = (
        df.groupby(
            ["ts_group","Time","Subject","Subject Code"]
        ).agg(
            Present_count=("is_present","sum"),
            Total_count=("is_present","count")
        ).reset_index()
    )

    summary["Attendance Stats"] = (
        "✅"+ summary["Present_count"].astype(str)+ "/" + summary["Total_count"].astype(str) + " Students"
    )

    display_df = (
        summary.sort_values(by="ts_group",ascending=False)[
            [
                "Time",
                "Subject",
                "Subject Code",
                "Attendance Stats"
            ]
        ]
    )

    st.dataframe(display_df, use_container_width=True, hide_index=True)


def login_teacher(username, password):
    if not username or not password:
        return False

    teacher = teacher_login(username, password)

    if teacher:
        st.session_state.user_role = "teacher"
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        sync_auth_query_params('teacher', teacher['teacher_id'])

        return True

    return False


def forgot_password():
    c1, c2 = st.columns([3, 1], vertical_alignment='center')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Back to Login", type='secondary', key='back_to_login', icon=':material/arrow_back:'):
            st.session_state.teacher_login_type = 'login'
            st.rerun()

    st.markdown("""
        <div style="text-align: center; margin-bottom: 20px; margin-top: 8px;">
            <div style="
                display: inline-flex; align-items: center; justify-content: center;
                width: 56px; height: 56px;
                background: linear-gradient(135deg, #FEF3C7, #FDE68A);
                border-radius: 16px;
                margin-bottom: 12px;
            ">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#D97706" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>
            </div>
            <h2 style="margin: 0 0 4px 0; font-size: 1.4rem; color: #0F172A;">Reset Password</h2>
            <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                Verify your identity via OTP to reset your password
            </p>
        </div>
    """, unsafe_allow_html=True)

    phone_number = st.text_input(
        "Enter registered phone number",
        placeholder="9876543210"
    )

    if "reset_otp" not in st.session_state:
        st.session_state.reset_otp = None

    if "reset_teacher" not in st.session_state:
        st.session_state.reset_teacher = None

    if "otp_verified" not in st.session_state:
        st.session_state.otp_verified = False

    if not st.session_state.otp_verified:
        if st.button("Send OTP", type='primary', use_container_width=True, icon=':material/send:'):

            if not phone_number:
                st.error("Enter phone number.")
                return

            teacher = get_teacher_by_phone(phone_number)

            if not teacher:
                st.error("No teacher found with this phone number.")
                return

            success, otp = send_otp(phone_number)

            if success:
                st.session_state.reset_otp = otp
                st.session_state.reset_teacher = teacher

                st.success("OTP sent successfully!")
            else:
                st.error("Failed to send OTP.")

        if st.session_state.reset_otp:
            entered_otp = st.text_input("Enter OTP",max_chars=6)

            if st.button("Verify OTP", type='primary', use_container_width=True, icon=':material/verified:'):
                if entered_otp == st.session_state.reset_otp:

                    st.session_state.otp_verified = True
                    st.success("OTP verified!")
                else:
                    st.error("Invalid OTP.")

    else:
        new_password = st.text_input(
            "New Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password"
        )

        if st.button("Update Password", type='primary', use_container_width=True, icon=':material/lock_reset:'):
            if not new_password or not confirm_password:
                st.error("All fields are required.")
                return

            if new_password != confirm_password:
                st.error("Passwords don't match.")
                return

            teacher_id = st.session_state.reset_teacher["teacher_id"]

            update_teacher_password(teacher_id,new_password)

            st.success("Password updated successfully!")

            st.session_state.reset_otp = None
            st.session_state.reset_teacher = None
            st.session_state.otp_verified = False

    footer_dashboard()


def teacher_screen_login():

    c1, c2 = st.columns([3, 1], vertical_alignment='center')
    with c1:
        header_dashboard()

    with c2:
        if st.button("Back to Home", type='secondary', key='loginbackbtn', icon=':material/arrow_back:'):
            st.session_state['login_type'] = None
            st.query_params.clear()
            st.rerun()

    # ── Login Card ──
    st.markdown("""
        <div style="text-align: center; margin-bottom: 24px; margin-top: 8px;">
            <div style="
                display: inline-flex; align-items: center; justify-content: center;
                width: 56px; height: 56px;
                background: linear-gradient(135deg, #EEF2FF, #E0E7FF);
                border-radius: 16px;
                margin-bottom: 12px;
            ">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#4F46E5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>
            </div>
            <h2 style="margin: 0 0 4px 0; font-size: 1.5rem; color: #0F172A;">
                Teacher Login
            </h2>
            <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                Sign in with your credentials to access the teacher portal
            </p>
        </div>
    """, unsafe_allow_html=True)

    teacher_username = st.text_input(
        "Username",
        placeholder='Enter your username'
    )

    teacher_pass = st.text_input(
        "Password",
        type='password',
        placeholder='Enter your password'
    )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button('Login', type='primary', icon=':material/login:', use_container_width=True):
            if login_teacher(teacher_username,teacher_pass):
                st.toast("Welcome back!",icon="👋🏻")
                import time
                time.sleep(1)
                st.rerun()
            else:
                st.error("Invalid Username and Password")

    with btnc2:
        if st.button('Register Instead', type='secondary', icon=':material/person_add:', use_container_width=True):
            st.session_state.teacher_login_type = 'register'
            st.rerun()

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    # Forgot Password
    if st.button("Forgot Password?",use_container_width=True,type='tertiary'):
        st.session_state.teacher_login_type = 'forgot_password'
        st.rerun()

    footer_dashboard()


def register_teacher(teacher_username,teacher_name,phone_number,teacher_pass,teacher_cnf_pass,invite_code):

    if (
        not teacher_username
        or not teacher_name
        or not phone_number
        or not teacher_pass
        or not teacher_cnf_pass
        or not invite_code
    ):
        return False, "All fields are required!"

    clean_username = teacher_username.strip().lower()
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", clean_username):
        return False, "Username must be 3–32 valid characters."
    if len(teacher_name.strip()) > 120:
        return False, "Please use a name shorter than 120 characters."
    if len(phone_number.strip()) < 8 or len(phone_number.strip()) > 16:
        return False, "Enter a valid phone number."

    correct_code = get_secret("TEACHER_INVITE_CODE")

    if not correct_code:
        return False, "Teacher invite code is not configured."

    if not hmac.compare_digest(str(invite_code), str(correct_code)):
        return False, "Invalid teacher invite code!"
    if teacher_pass != teacher_cnf_pass:
        return False, "Password doesn't match"

    clean_name = teacher_name.strip()
    clean_phone = phone_number.strip()
    if not clean_name:
        return False, "Enter the teacher’s full name."
    if not re.fullmatch(r"\+?[0-9]{8,15}", clean_phone):
        return False, "Enter a phone number with 8–15 digits, optionally starting with +."
    if len(teacher_pass) < 10 or not any(c.isalpha() for c in teacher_pass) or not any(c.isdigit() for c in teacher_pass):
        return False, "Password must be at least 10 characters and include a letter and a number."
    if len(teacher_pass.encode("utf-8")) > 72:
        return False, "Password must not exceed 72 UTF-8 bytes."

    try:
        if check_teacher_exists(clean_username):
            return False, "Username already taken!"
        _, phone_saved = create_teacher(
            clean_username,
            teacher_pass,
            clean_name,
            clean_phone,
            return_phone_status=True,
        )
        if phone_saved:
            return True, "Teacher account created successfully. You can log in now."
        return True, (
            "Teacher account created, but the phone number could not be saved because "
            "the database migration is pending. Phone-based password recovery will "
            "not work until migrations/20261026_admin_dashboard_schema_refresh.sql "
            "is applied. You can log in now."
        )

    except TeacherAccountSchemaError as error:
        return False, str(error)
    except ValueError as error:
        return False, str(error)
    except Exception as error:
        code = getattr(error, "code", None)
        if code == "23505":
            return False, "Username or phone number is already registered."
        if code:
            return False, f"Teacher registration failed because of a database error ({code}). Check the required schema and connection."
        return False, "Teacher registration failed. Check the database connection and try again."

def teacher_screen_register():
    c1, c2 = st.columns([3, 1], vertical_alignment='center')

    with c1:
        header_dashboard()

    with c2:
        if st.button("Back to Home", type='secondary', key='loginbackbtn', icon=':material/arrow_back:'):
            st.session_state['login_type'] = None
            st.query_params.clear()
            st.rerun()

    # ── Register Header ──
    st.markdown("""
        <div style="text-align: center; margin-bottom: 24px; margin-top: 8px;">
            <div style="
                display: inline-flex; align-items: center; justify-content: center;
                width: 56px; height: 56px;
                background: linear-gradient(135deg, #F0FDF4, #DCFCE7);
                border-radius: 16px;
                margin-bottom: 12px;
            ">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#16A34A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path>
                    <circle cx="9" cy="7" r="4"></circle>
                    <line x1="19" y1="8" x2="19" y2="14"></line>
                    <line x1="22" y1="11" x2="16" y2="11"></line>
                </svg>
            </div>
            <h2 style="margin: 0 0 4px 0; font-size: 1.5rem; color: #0F172A;">
                Create Teacher Account
            </h2>
            <p style="color: #64748B; font-size: 0.9rem; margin: 0;">
                Register your profile to start managing classes
            </p>
        </div>
    """, unsafe_allow_html=True)

    teacher_username = st.text_input(
        "Username",
        placeholder='Choose a username'
    )

    teacher_name = st.text_input(
        "Full Name",
        placeholder='Enter your full name'
    )

    phone_number = st.text_input(
        "Phone Number",
        placeholder="9876543210"
    )

    col1, col2 = st.columns(2)
    with col1:
        teacher_pass = st.text_input(
            "Password",
            type='password',
            placeholder='Create a password'
        )
    with col2:
        teacher_cnf_pass = st.text_input(
            "Confirm Password",
            type='password',
            placeholder='Re-enter password'
        )

    invite_code = st.text_input(
        "Teacher Invite Code",
        type="password",
        placeholder="Enter teacher invite code"
    )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button('Register Now', type='primary', icon=':material/person_add:', use_container_width=True):
            success, message = register_teacher(
                teacher_username,
                teacher_name,
                phone_number,
                teacher_pass,
                teacher_cnf_pass,
                invite_code
            )

            if success:
                if "migration is pending" in message:
                    st.warning(message)
                else:
                    st.success(message)
                import time
                time.sleep(2)
                st.session_state.teacher_login_type = "login"
                st.rerun()

            else:
                st.error(message)

    with btnc2:
        if st.button('Login Instead', type='secondary', icon=':material/login:', use_container_width=True):
            st.session_state.teacher_login_type = 'login'
            st.rerun()

    footer_dashboard()
