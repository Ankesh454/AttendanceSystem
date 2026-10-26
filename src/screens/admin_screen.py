"""Administrative dashboard for managing the attendance application's records."""
import pandas as pd
import numpy as np
import streamlit as st
from datetime import date, datetime, timedelta, timezone
from html import escape
from PIL import Image

from src.admin import service
from src.auth.session_tokens import sync_auth_query_params, verify_session_token
from src.pipelines.face_pipeline import get_face_embeddings, get_trained_model
from src.pipelines.voice_pipeline import get_voice_embedding


def _restore_admin_session():
    if st.session_state.get("is_logged_in") and st.session_state.get("user_role") == "admin":
        return
    param_role = st.query_params.get("role")
    param_uid = st.query_params.get("uid")
    param_auth = st.query_params.get("auth")
    if param_role == "admin" and verify_session_token(param_auth, "admin", param_uid):
        profile = service.get_admin_by_id(param_uid)
        if profile and profile.get("is_active", True):
            st.session_state.update({
                "is_logged_in": True,
                "user_role": "admin",
                "login_type": "admin",
                "admin_data": profile,
            })


def admin_screen():
    _restore_admin_session()

    if st.session_state.get("is_logged_in") and st.session_state.get("user_role") != "admin":
        st.error("This account cannot access the Admin portal.")
        return

    if not (st.session_state.get("is_logged_in") and st.session_state.get("user_role") == "admin"):
        _admin_styles()
        _admin_login()
        return

    _dashboard()


def _admin_login():
    _, panel, _ = st.columns([1, 1.25, 1])
    with panel:
        with st.container(border=True):
            st.markdown("### 🎓 AI Attendance System")
            st.title("Admin sign in")
            st.caption("Access is limited to authorized system administrators.")
            with st.form("admin_login", clear_on_submit=True):
                username = st.text_input("Username", placeholder="Administrator username")
                password = st.text_input(
                    "Password",
                    type="password",
                    help="Enter your admin password as defined in your .env file (ADMIN_PASSWORD) or your account password.",
                    placeholder="Your admin password",
                )
                submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
    if submitted:
        try:
            profile = service.admin_login(username, password)
            if profile:
                _start_session(profile)
            else:
                st.error("Invalid username or password.")
        except Exception as error:
            st.error("Admin sign-in failed. Check database configuration.")
            st.caption(type(error).__name__)


def _start_session(profile):
    st.session_state.update({
        "is_logged_in": True,
        "user_role": "admin",
        "login_type": "admin",
        "admin_data": profile,
    })
    sync_auth_query_params("admin", profile["admin_id"])
    st.rerun()


def _dashboard():
    admin = st.session_state.get("admin_data") or {}
    _admin_styles()

    st.sidebar.markdown("<div class='admin-brand'><span class='admin-logo'>◉</span><span><b>SnapShot Class</b><small>AI Attendance System</small></span></div>", unsafe_allow_html=True)
    st.sidebar.caption(f"Signed in as **{admin.get('name', 'Administrator')}**")
    sections = ["Dashboard", "Students", "Teachers", "Subjects and Sections",
                "Student Enrollments", "Attendance Records", "Reports and CSV Export",
                "Account Management", "Settings and System Status"]
    menu_icons = {
        "Dashboard": "⌂", "Students": "🧑🏻‍🎓", "Teachers": "👨🏻‍🏫", "Subjects and Sections": "▣",
        "Student Enrollments": "📥", "Attendance Records": "🔖", "Reports and CSV Export": "📄",
        "Account Management": "🏛️", "Settings and System Status": "⚙️",
    }
    menu_labels = {"Subjects and Sections": "Classes / Subjects", "Reports and CSV Export": "Reports",
                   "Settings and System Status": "Settings / System"}
    selected = st.sidebar.radio(
        "Admin navigation", sections, key="admin_section", label_visibility="collapsed",
        format_func=lambda item: f"{menu_icons[item]}   {menu_labels.get(item, item)}",
    )
    if st.sidebar.button("Log out", icon=":material/logout:", use_container_width=True):
        for key in ("is_logged_in", "user_role", "login_type", "admin_data", "admin_section"):
            st.session_state.pop(key, None)
        st.query_params.clear()
        st.rerun()

    search_col, identity_col = st.columns([4, 1], vertical_alignment="center")
    with search_col:
        global_query = st.text_input("Search records", placeholder="⌕  Search students, teachers, subjects…",
                                     label_visibility="collapsed", key="admin_global_search").strip()
    with identity_col:
        st.markdown(f"**👤 {escape(str(admin.get('name', 'Administrator')))}**  \n<small>Administrator</small>", unsafe_allow_html=True)

    try:
        with st.spinner("Loading administrative records…"):
            data = service.dashboard_data()
    except Exception as error:
        st.sidebar.markdown("<div class='admin-system-state offline'>● System unavailable<br><small>Supabase connection failed</small></div>", unsafe_allow_html=True)
        st.error("Supabase data could not be loaded. Check the connection, database permissions, and required schema.")
        st.caption(_safe_error(error))
        if selected == "Settings and System Status":
            st.subheader("Connection status")
            st.error("Dashboard table queries are currently failing; schema capability cannot be verified until Supabase responds.")
            st.caption("The migration is additive and checks existing duplicates before creating unique indexes. Review it in Supabase SQL Editor before applying; this app does not apply it automatically.")
        return

    st.sidebar.markdown("<div class='admin-system-state'>● System online<br><small>Supabase connected</small></div>", unsafe_allow_html=True)

    students, teachers = data["students"], data["teachers"]
    subjects, attendance = data["subjects"], data["attendance"]
    counts = data.get("counts", {})
    capabilities = data.get("capabilities", {})
    missing_features = []
    for key, field, label in (
        ("student_status", "students.is_active", "student status"),
        ("teacher_status", "teachers.is_active", "teacher status"),
        ("teacher_phone", "teachers.phone_number", "teacher contact and phone recovery"),
        ("admin_status", "admins.is_active", "admin account status"),
    ):
        if not capabilities.get(key, False):
            missing_features.append((field, label))
    if global_query:
        _global_search(global_query, students, teachers, subjects, attendance)
    st.markdown(f"<div class='admin-eyebrow'>AI ATTENDANCE SYSTEM · ADMIN</div><h1 class='admin-title'>{escape(selected)}</h1>", unsafe_allow_html=True)
    descriptions = {
        "Dashboard": "A live overview of attendance and your institution’s records.",
        "Students": "Manage student profiles and sign-in access.",
        "Teachers": "Manage teacher accounts and subject assignments.",
        "Subjects and Sections": "Organize courses, sections, and assigned teachers.",
        "Student Enrollments": "Manage student membership across subjects.",
        "Attendance Records": "Review, filter, export, and correct attendance.",
        "Reports and CSV Export": "Build a date based attendance report for download.",
        "Account Management": "Manage authorized administrator accounts.",
        "Settings and System Status": "Review database connectivity and schema readiness.",
    }
    st.markdown(f'<p class="admin-subtitle">{escape(descriptions[selected])}</p>', unsafe_allow_html=True)
    if selected == "Dashboard" and missing_features:
        st.caption("Some account controls need the Supabase migration. Open Settings and System Status for the exact missing fields.")

    if selected == "Dashboard":
        _overview(data)
    elif selected == "Students":
        _students(students, capabilities.get("student_status", True))
    elif selected == "Teachers":
        _teachers(teachers, capabilities.get("teacher_status", True), capabilities.get("teacher_phone", True))
    elif selected == "Subjects and Sections":
        _subjects(subjects, teachers, students)
    elif selected == "Student Enrollments":
        _enrollments(subjects, students)
    elif selected == "Attendance Records":
        _attendance(attendance, students, subjects)
    elif selected == "Reports and CSV Export":
        _reports(data)
    elif selected == "Account Management":
        _account_management(admin)
    else:
        _system_status(data)


def _global_search(query, students, teachers, subjects, attendance):
    needle = query.casefold()
    matches = []
    for kind, rows, keys in (
        ("Student", students, ("student_id", "name", "username")),
        ("Teacher", teachers, ("teacher_id", "name", "username", "phone_number")),
        ("Subject", subjects, ("subject_id", "subject_code", "name", "section")),
        ("Attendance", attendance, ("id", "timestamp", "student_id", "subject_id", "is_present")),
    ):
        for row in rows:
            if any(needle in str(row.get(key, "") or "").casefold() for key in keys):
                matches.append({"Record type": kind, "ID": row.get("student_id", row.get("teacher_id", row.get("subject_id", row.get("id")))),
                                "Name / details": row.get("name", row.get("subject_code", row.get("timestamp", "Attendance record"))),
                                "Status": ("Present" if row.get("is_present") else "Absent") if kind == "Attendance" else ("Active" if row.get("is_active", True) else "Inactive")})
    with st.container(border=True):
        st.markdown(f"#### Search results · {len(matches)}")
        if matches:
            st.dataframe(pd.DataFrame(matches[:50]), width="stretch", hide_index=True)
        else:
            st.caption("No matching records.")


def _admin_styles():
    st.markdown("""
    <style>
      .stApp,[data-testid="stAppViewContainer"]{background:#f7f9fd;color:#22324d;font-family:Inter,Arial,sans-serif}
      [data-testid="stMainBlockContainer"],.main .block-container{max-width:100%!important;padding:1.5rem 2.5rem 3rem!important;box-sizing:border-box!important;color:#233450}
      [data-testid="stMainBlockContainer"] h1,[data-testid="stMainBlockContainer"] h2,[data-testid="stMainBlockContainer"] h3{color:#14284a;letter-spacing:-.025em}
      [data-testid="stSidebar"]{background:#14284a!important;border-right:1px solid #dce4ef!important}
      [data-testid="stSidebarNav"],#MainMenu,footer,[data-testid="stDecoration"],.stDeployButton{display:none!important}
      [data-testid="stHeader"]{background:transparent!important;z-index:99!important}
      [data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"]{display:inline-flex!important;visibility:visible!important}
      [data-testid="stExpandSidebarButton"] button,[data-testid="stSidebarCollapsedControl"] button,[data-testid="collapsedControl"] button{background:#ffffff!important;color:#14284a!important;border:1px solid #c5d0df!important;border-radius:8px!important;box-shadow:0 2px 8px rgba(20,40,74,.12)!important}
      [data-testid="stExpandSidebarButton"] svg,[data-testid="stSidebarCollapsedControl"] svg,[data-testid="collapsedControl"] svg{fill:#14284a!important;color:#14284a!important}
      [data-testid="stSidebarCollapseButton"] button{color:#edf3ff!important}
      [data-testid="stSidebarCollapseButton"] svg{fill:#edf3ff!important}
      [data-testid="stSidebar"] *{color:#edf3ff}
      [data-testid="stSidebar"] button{background:#22395e!important;color:#fff!important;border:1px solid #3b5277!important}
      .admin-brand{display:flex;gap:9px;align-items:center;padding:.35rem 0 1rem;font-size:.92rem;line-height:1.2}
      .admin-brand small{display:block;color:#aebfda;font-size:.66rem;font-weight:400;margin-top:3px}
      .admin-logo{width:32px;height:32px;display:flex;align-items:center;justify-content:center;border-radius:50%;background:#2f6fed;color:white!important;font-size:1.2rem}
      .admin-system-state{margin-top:1.2rem;background:#1b3156;border:1px solid #2b4774;border-radius:7px;padding:10px 11px;color:#42d392;font-size:.75rem;font-weight:600}
      .admin-system-state small{display:block;color:#b6c5dc;font-size:.65rem;font-weight:400;padding-left:12px;margin-top:3px}
      .admin-system-state.offline{color:#ff897e}
      [data-testid="stSidebar"] [data-testid="stRadio"] label{padding:7px 9px;border-radius:6px;margin:.06rem 0;font-size:.82rem}
      [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#2f6fed}
      [data-testid="stSidebar"] [data-testid="stRadio"] label>div:first-child{display:none}
      [data-testid="stMetric"]{background:transparent;border:0;padding:0;box-shadow:none}
      [data-testid="stMetricLabel"]{color:#63748f;font-size:.74rem}
      [data-testid="stMetricValue"]{color:#14284a;font-size:1.55rem;font-weight:700}
      [data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-color:#e2e8f2;border-radius:9px;box-shadow:0 2px 7px rgba(21,45,82,.035)}
      [data-testid="stDataFrame"]{border:1px solid #e5eaf2;border-radius:8px;overflow:hidden;background:#fff}
      [data-testid="stForm"]{background:#fff;border:1px solid #e5eaf2;border-radius:9px;padding:.85rem 1rem}
      [data-testid="stMainBlockContainer"] [data-testid="stTextInput"] [data-baseweb="input"],
      [data-testid="stMainBlockContainer"] [data-testid="stTextArea"] [data-baseweb="textarea"],
      [data-testid="stMainBlockContainer"] [data-testid="stNumberInput"] [data-baseweb="input"],
      [data-testid="stMainBlockContainer"] [data-testid="stDateInput"] [data-baseweb="input"],
      [data-testid="stMainBlockContainer"] input,[data-testid="stMainBlockContainer"] textarea,
      [data-testid="stMainBlockContainer"] [data-baseweb="input"],[data-testid="stMainBlockContainer"] [data-baseweb="textarea"]{background:#fff!important;color:#233450!important;border:1px solid #9aabc0!important;border-radius:6px!important;caret-color:#2f6fed;min-height:40px}
      [data-testid="stMainBlockContainer"] [data-baseweb="input"] input,[data-testid="stMainBlockContainer"] [data-baseweb="textarea"] textarea{background:transparent!important;color:#233450!important;border:0!important}
      [data-testid="stMainBlockContainer"] input::placeholder,[data-testid="stMainBlockContainer"] textarea::placeholder{color:#687991!important;opacity:1}
      [data-testid="stMainBlockContainer"] [data-baseweb="select"]>div{background:#fff!important;color:#233450!important;border:1px solid #9aabc0!important;border-radius:6px!important;min-height:40px}
      [data-testid="stMainBlockContainer"] button[kind="primary"]{background:#2f6fed!important;color:#fff!important;border:1px solid #2f6fed;border-radius:6px;box-shadow:none}
      [data-testid="stMainBlockContainer"] button[kind="secondary"],[data-testid="stMainBlockContainer"] button:not([kind="primary"]){background:#fff!important;color:#233450!important;border:1px solid #c5d0df;border-radius:6px}
      [data-testid="stMainBlockContainer"] button:disabled{color:#64748b!important;opacity:.75}
      [data-testid="stMainBlockContainer"] [data-baseweb="select"] *{color:#233450}
      .admin-eyebrow{color:#607394;font-size:.66rem;font-weight:650;letter-spacing:.12em;margin:0 0 .18rem}
      .admin-title{font-size:1.72rem;font-weight:700;line-height:1.14;margin:0}
      .admin-subtitle{color:#64748b;font-size:.82rem;margin:.25rem 0 .8rem}
      .admin-stat-icon{width:32px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1rem;margin-bottom:.55rem}
      @media(max-width:850px){[data-testid="stMainBlockContainer"]{padding:.8rem .8rem 2rem}[data-testid="stSidebar"]{min-width:200px;max-width:200px}}
      @media(max-width:600px){[data-testid="stSidebar"]{min-width:unset;max-width:unset}[data-testid="stMetricValue"]{font-size:1.25rem}}
    </style>
    """, unsafe_allow_html=True)


def _overview(data):
    students, teachers, subjects, attendance = (data[key] for key in ("students", "teachers", "subjects", "attendance"))
    counts = data.get("counts", {})
    admin_name = (st.session_state.get("admin_data") or {}).get("name", "Administrator")
    intro, date_col = st.columns([4, 1], vertical_alignment="bottom")
    with intro:
        st.markdown(f"### Welcome, {escape(str(admin_name))}")
        st.caption("Here’s what’s happening with your AI Attendance System today.")
    with date_col:
        period = st.selectbox("Reporting period", ["Today", "Last 7 days", "Last 30 days", "All time"], index=2, label_visibility="collapsed")
    start = {"Today": date.today(), "Last 7 days": date.today() - timedelta(days=6),
             "Last 30 days": date.today() - timedelta(days=29), "All time": date.min}[period]
    relevant = [row for row in attendance if str(row.get("timestamp") or "")[:10] >= start.isoformat()]
    present = sum(bool(row.get("is_present")) for row in relevant)
    absent = len(relevant) - present
    today = date.today().isoformat()
    attendance_today = sum(str(row.get("timestamp") or "")[:10] == today for row in attendance)
    values = [("Total Students", counts.get("students", len(students)), "♙", "#eaf1ff", "#2f6fed", "Students"),
              ("Total Teachers", counts.get("teachers", len(teachers)), "♟", "#e7f8f1", "#13a56b", "Teachers"),
              ("Total Subjects", counts.get("subjects", len(subjects)), "▣", "#f2eaff", "#9654dd", "Subjects and Sections"),
              ("Attendance Today", attendance_today, "◷", "#fff0ed", "#ef6a5b", "Attendance Records")]
    cards = st.columns(4)
    for col, (label, value, icon, icon_bg, icon_color, destination) in zip(cards, values):
        with col:
            with st.container(border=True):
                st.markdown(f"<div class='admin-stat-icon' style='background:{icon_bg};color:{icon_color}'>{icon}</div>", unsafe_allow_html=True)
                st.metric(label, value)
                st.button("Open section  ›", key=f"overview_{destination}", on_click=_navigate, args=(destination,), use_container_width=True)

    st.markdown("#### Attendance overview")
    chart, activity = st.columns([1.45, 1], gap="large")
    with chart:
        with st.container(border=True):
            st.markdown(f"**{period}** · {len(relevant):,} records")
            summary_cols = st.columns(3)
            summary_cols[0].metric("Present", present)
            summary_cols[1].metric("Absent", absent)
            percent = round(100 * present / len(relevant)) if relevant else 0
            summary_cols[2].metric("Present rate", f"{percent}%")
            daily = {}
            for row in relevant:
                day = str(row.get("timestamp") or "")[:10]
                if day:
                    daily.setdefault(day, {"Present": 0, "Absent": 0})
                    daily[day]["Present" if row.get("is_present") else "Absent"] += 1
            if daily:
                frame = pd.DataFrame.from_dict(daily, orient="index").sort_index().tail(14)
                st.bar_chart(frame, height=230)
            else:
                st.info("Attendance activity will appear here once a class is recorded.")
    with activity:
        with st.container(border=True):
            st.markdown("#### Recent activity")
            if attendance:
                student_by_id = {str(r.get("student_id")): r.get("name", "Student") for r in students}
                subject_by_id = {str(r.get("subject_id")): r.get("name", "Subject") for r in subjects}
                recent = sorted(attendance, key=lambda row: str(row.get("timestamp", "")), reverse=True)[:6]
                for row in recent:
                    c1, c2 = st.columns([4, 1])
                    c1.markdown(f"**{escape(str(student_by_id.get(str(row.get('student_id')), 'Student')))}** · {escape(str(subject_by_id.get(str(row.get('subject_id')), 'Subject')))}")
                    c1.caption(str(row.get("timestamp") or "")[:16].replace("T", " "))
                    c2.markdown("🟢 Present" if row.get("is_present") else "🔴 Absent")
                    st.divider()
                st.button("View attendance →", key="overview_attendance_all", on_click=_navigate, args=("Attendance Records",))
            else:
                st.info("No attendance activity yet.")

    st.markdown("#### Quick actions")
    actions = [("＋ Add student", "Students"), ("＋ Add teacher", "Teachers"),
               ("＋ Add subject", "Subjects and Sections"), ("Manage enrollments", "Student Enrollments")]
    action_cols = st.columns(4)
    for col, (label, destination) in zip(action_cols, actions):
        col.button(label, key=f"quick_{destination}", on_click=_navigate, args=(destination,), use_container_width=True)

    st.markdown("#### Recent records")
    left, right = st.columns(2, gap="large")
    with left, st.container(border=True):
        st.markdown("##### Recent students")
        if students:
            student_frame = pd.DataFrame(sorted(students, key=lambda row: str(row.get("created_at", "")), reverse=True)[:5])
            shown = [key for key in ("student_id", "name", "username", "created_at") if key in student_frame]
            st.dataframe(_format_created_at(student_frame[shown]), width="stretch", hide_index=True)
        else:
            st.info("No student records yet.")
    with right, st.container(border=True):
        st.markdown("##### Recent attendance records")
        if attendance:
            frame = _attendance_frame(sorted(attendance, key=lambda row: str(row.get("timestamp", "")), reverse=True)[:5], students, subjects)
            st.dataframe(frame, width="stretch", hide_index=True)
        else:
            st.info("No attendance records yet.")


def _navigate(section):
    st.session_state["admin_section"] = section


def _choose_new_student():
    st.session_state["admin_show_student_form"] = True
    st.session_state["admin_student_select"] = "Choose a student to edit"


def _close_student_form():
    st.session_state["admin_show_student_form"] = False


def _choose_new_teacher():
    st.session_state["admin_teacher_select"] = "New teacher"


def _choose_new_subject():
    st.session_state["admin_subject_select"] = "New subject"


def _attendance_frame(rows, students, subjects):
    student_names = {str(row.get("student_id")): row.get("name") for row in students}
    subject_names = {str(row.get("subject_id")): f"{row.get('name')} · {row.get('section', '')}" for row in subjects}
    return pd.DataFrame([{
        "Time": row.get("timestamp"), "Student": student_names.get(str(row.get("student_id")), row.get("student_id")),
        "Subject": subject_names.get(str(row.get("subject_id")), row.get("subject_id")),
        "Status": "Present" if row.get("is_present") else "Absent", "Record ID": row.get("id")
    } for row in rows])


def _readable_datetime(value):
    if value is None or pd.isna(value) or not str(value).strip():
        return "—"
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).strftime("%b %d, %Y · %I:%M %p")
    except (TypeError, ValueError):
        return str(value)


def _format_created_at(frame):
    if "created_at" not in frame.columns:
        return frame
    formatted = frame.copy()
    formatted["created_at"] = formatted["created_at"].map(_readable_datetime)
    return formatted


def _download_csv(label, frame, filename):
    st.download_button(label, frame.to_csv(index=False).encode("utf-8-sig"), filename,
                       "text/csv", icon=":material/download:", use_container_width=False)


def _searchable_table(rows, columns, label):
    df = pd.DataFrame(rows)
    if df.empty:
        st.caption(f"No {label.lower()} found.")
        return df
    term = st.text_input(f"Search {label.lower()}", key=f"search_{label}").strip().lower()
    if term:
        mask = df.astype(str).apply(lambda col: col.str.lower().str.contains(term, na=False)).any(axis=1)
        df = df[mask]
    if "is_active" in df.columns:
        status = st.selectbox(f"{label} account status", ["All", "Active", "Inactive"], key=f"status_{label}")
        if status != "All":
            df = df[df["is_active"].fillna(True).astype(bool) == (status == "Active")]
        df["is_active"] = df["is_active"].fillna(True).map({True: "🟢 Active", False: "⚪ Inactive"})
    shown = [column for column in columns if column in df.columns]
    display_df = _format_created_at(df[shown])
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    _download_csv(f"Export {label.lower()} CSV", display_df, f"{label.lower().replace(' ', '_')}.csv")
    return df


def _run_action(action, success):
    try:
        action()
        st.success(success)
        st.rerun()
    except (ValueError, PermissionError) as error:
        st.error(str(error))
    except Exception as error:
        st.error("The operation failed. No success was reported; check constraints and database configuration.")
        st.caption(_safe_error(error))


def _remove_record(entity, record_id, action, button_container=None):
    if not record_id:
        return
    state_key = f"confirm_remove_{entity}"
    if button_container is None:
        clicked = st.button(f"Remove selected {entity}", key=f"remove_{entity}_{record_id}")
    else:
        with button_container:
            clicked = st.button(f"Remove selected {entity}", key=f"remove_{entity}_{record_id}", use_container_width=True)
    if clicked:
        st.session_state[state_key] = str(record_id)
    if st.session_state.get(state_key) == str(record_id):
        st.warning(f"Confirm removal of this {entity}. Related enrollment or attendance history may prevent deletion.")
        confirm_col, cancel_col = st.columns(2)
        if confirm_col.button("Confirm remove", key=f"confirm_remove_{entity}_{record_id}", type="primary"):
            st.session_state.pop(state_key, None)
            _run_action(action, f"{entity.title()} removed.")
        if cancel_col.button("Cancel", key=f"cancel_remove_{entity}_{record_id}"):
            st.session_state.pop(state_key, None)
            st.rerun()


def _safe_error(error):
    """Show useful database diagnostics without exposing credentials or row data."""
    code = getattr(error, "code", None)
    message = getattr(error, "message", None)
    if message:
        return f"{code}: {message}" if code else str(message)
    return type(error).__name__


def _students(rows, supports_status=True):
    heading, action_col = st.columns([5, 1], vertical_alignment="center")
    heading.subheader("Student Management")
    action_col.button("＋ Add Student", key="student_add_action", type="primary", use_container_width=True,
                      on_click=_choose_new_student)
    st.caption("Manage student profiles and login credentials. Student IDs are generated by Supabase automatically.")
    st.markdown("#### Manage list")
    _searchable_table(rows, ["student_id", "name", "username", "is_active", "created_at"], "Students")
    options = {f"{row.get('student_id')} · {row.get('name')}": row for row in rows}
    if st.session_state.get("admin_student_select") not in [None, "Choose a student to edit", *options.keys()]:
        st.session_state.pop("admin_student_select", None)
    select_col, remove_col = st.columns([4, 1], vertical_alignment="bottom")
    selection = select_col.selectbox("Select a student to edit or remove", ["Choose a student to edit", *options.keys()], key="admin_student_select")
    current = options.get(selection, {})
    student_selected = bool(current.get("student_id"))
    with remove_col:
        remove_clicked = st.button("Remove", key="remove_student_btn", type="primary", icon=":material/delete:", use_container_width=True, disabled=not student_selected)
    if student_selected and remove_clicked:
        st.session_state["confirm_remove_student"] = str(current["student_id"])
    if student_selected and st.session_state.get("confirm_remove_student") == str(current["student_id"]):
        st.warning("Confirm removal of this student. Related enrollment or attendance history may prevent deletion.")
        confirm_col, cancel_col = st.columns(2)
        if confirm_col.button("Confirm remove", key=f"confirm_remove_student_{current['student_id']}", type="primary"):
            st.session_state.pop("confirm_remove_student", None)
            _run_action(lambda: service.delete_student(current["student_id"]), "Student removed.")
        if cancel_col.button("Cancel", key=f"cancel_remove_student_{current['student_id']}"):
            st.session_state.pop("confirm_remove_student", None)
            st.rerun()
    show_form = bool(current) or st.session_state.get("admin_show_student_form", False)
    if not show_form:
        st.info("Choose Add Student to create a profile, or select a student above to edit or remove one.")
        return
    with st.container(border=True):
        title_col, close_col = st.columns([5, 1], vertical_alignment="center")
        title_col.markdown("#### Add student" if not current else f"#### Edit {current.get('name', 'student')}")
        if not current:
            close_col.button("Close", key="close_student_form", on_click=_close_student_form)
            st.caption("Student IDs are assigned automatically. Face and voice enrollment are optional.")
            face_photo = st.camera_input("Capture a face photo for FaceID", key="admin_student_face")
            voice_audio = st.audio_input("Record a voice sample (optional)", key="admin_student_voice")
        else:
            face_photo = voice_audio = None
        with st.form("student_edit_form"):
            name_col, username_col = st.columns(2)
            with name_col:
                name = st.text_input("Student name", value=current.get("name", ""), placeholder="e.g. Alex Morgan")
            with username_col:
                username = st.text_input("Username (optional)", value=current.get("username") or "", placeholder="Leave blank for FaceID only")
            password = st.text_input("Set or reset password (optional)", type="password", help="Enter a username too if you want password sign-in.")
            active = st.checkbox("Account active", value=bool(current.get("is_active", True))) if supports_status else None
            saved = st.form_submit_button("Save student", type="primary", icon=":material/save:")
    if saved:
        def save_student_record():
            face_embedding = None
            voice_embedding = None
            if face_photo is not None:
                image = np.array(Image.open(face_photo).convert("RGB"))
                embeddings = get_face_embeddings(image)
                if len(embeddings) != 1:
                    raise ValueError("Face enrollment requires exactly one clearly visible face.")
                face_embedding = embeddings[0].tolist()
            if voice_audio is not None:
                voice_embedding = get_voice_embedding(voice_audio.getvalue())
                if voice_embedding is None:
                    raise ValueError("Voice enrollment failed. Record a clear sample at least a few seconds long.")
            result = service.save_student(
                current.get("student_id"), name, username, password, active,
                face_embedding, voice_embedding,
            )
            get_trained_model.clear()
            st.session_state["admin_show_student_form"] = False
            return result
        _run_action(save_student_record, "Student saved.")


def _teachers(rows, supports_status=True, supports_phone=True):
    heading, action_col = st.columns([5, 1], vertical_alignment="center")
    heading.subheader("Teacher Management")
    action_col.button("＋ Add Teacher", key="teacher_add_action", type="primary", use_container_width=True,
                       on_click=_choose_new_teacher)
    st.markdown("#### Manage list")
    _searchable_table(rows, ["teacher_id", "name", "username", "phone_number", "is_active", "created_at"], "Teachers")
    options = {f"{row.get('teacher_id')} · {row.get('name')}": row for row in rows}
    selection = st.selectbox("Edit teacher", ["New teacher", *options.keys()], key="admin_teacher_select")
    current = options.get(selection, {})
    with st.form("teacher_edit_form"):
        name = st.text_input("Name", value=current.get("name", ""))
        username = st.text_input("Username", value=current.get("username", ""))
        phone_value = st.text_input(
            "Phone number", value=current.get("phone_number", ""),
            placeholder="e.g. +919876543210",
            help=None if supports_phone else "The phone column is not available until the admin dashboard migration is applied.",
        )
        password = st.text_input("Set or reset password", type="password", help="Required for new accounts.")
        active = st.checkbox("Account active", value=bool(current.get("is_active", True))) if supports_status else None
        saved = st.form_submit_button("Save teacher", type="primary")
    if saved:
        if not current.get("teacher_id") and not password:
            st.error("Set an initial password for a new teacher.")
        elif supports_phone and not current.get("teacher_id") and not phone_value.strip():
            st.error("Enter a phone number for the new teacher.")
        else:
            phone = phone_value if supports_phone else None
            _run_action(lambda: service.save_teacher(current.get("teacher_id"), name, username, password, active, phone), "Teacher saved.")
    _remove_record("teacher", current.get("teacher_id"), lambda: service.delete_teacher(current.get("teacher_id")))


def _subjects(rows, teachers, students):
    heading, action_col = st.columns([5, 1], vertical_alignment="center")
    heading.subheader("Classes & Subjects")
    action_col.button("＋ Add Subject", key="subject_add_action", type="primary", use_container_width=True,
                       on_click=_choose_new_subject)
    st.markdown("#### Manage list")
    _searchable_table(rows, ["subject_id", "subject_code", "name", "section", "teacher_id", "created_at"], "Subjects")
    teacher_labels = {f"{row.get('name')} · {row.get('teacher_id')}": row.get("teacher_id") for row in teachers}
    options = {f"{row.get('subject_id')} · {row.get('name')}": row for row in rows}
    selection = st.selectbox("Edit subject", ["New subject", *options.keys()], key="admin_subject_select")
    current = options.get(selection, {})
    teacher_names = list(teacher_labels)
    current_teacher = next((key for key, value in teacher_labels.items() if value == current.get("teacher_id")), None)
    with st.form("subject_edit_form"):
        code = st.text_input("Subject code", value=current.get("subject_code", ""))
        name = st.text_input("Name", value=current.get("name", ""))
        section = st.text_input("Section", value=current.get("section", ""))
        teacher = st.selectbox("Assigned teacher", teacher_names, index=teacher_names.index(current_teacher) if current_teacher in teacher_names else None, placeholder="Select a teacher")
        saved = st.form_submit_button("Save subject", type="primary")
    if saved:
        if not teacher:
            st.error("Choose an assigned teacher.")
        else:
            _run_action(lambda: service.save_subject(current.get("subject_id"), code, name, section, teacher_labels[teacher]), "Subject saved.")

    _remove_record("subject", current.get("subject_id"), lambda: service.delete_subject(current.get("subject_id")))


def _enrollment_rows():
    service.require_admin()
    from src.database.config import supabase
    return supabase.table("subject_students").select("subject_id,student_id").execute().data or []


def _attendance(rows, students, subjects):
    st.subheader("Attendance review and correction")
    student_filter = st.selectbox("Student filter", ["All students", *[f"{r.get('name')} · {r.get('student_id')}" for r in students]], key="attendance_student_filter")
    subject_filter = st.selectbox("Subject filter", ["All subjects", *[f"{r.get('name')} · {r.get('subject_code')}" for r in subjects]], key="attendance_subject_filter")
    status_filter = st.selectbox("Status", ["All", "Present", "Absent"], key="attendance_status_filter")
    date_range = st.date_input("Date range", value=(date.today() - timedelta(days=29), date.today()), key="attendance_date_filter")
    student_by_label = {f"{r.get('name')} · {r.get('student_id')}": r.get("student_id") for r in students}
    subject_by_label = {f"{r.get('name')} · {r.get('subject_code')}": r.get("subject_id") for r in subjects}
    filtered = []
    for row in rows:
        timestamp = str(row.get("timestamp") or "")
        if student_filter != "All students" and row.get("student_id") != student_by_label[student_filter]: continue
        if subject_filter != "All subjects" and row.get("subject_id") != subject_by_label[subject_filter]: continue
        if status_filter == "Present" and not row.get("is_present"): continue
        if status_filter == "Absent" and row.get("is_present"): continue
        if date_range and len(date_range) == 2 and not (date_range[0].isoformat() <= timestamp[:10] <= date_range[1].isoformat()): continue
        filtered.append(row)
    if filtered:
        frame = _attendance_frame(filtered, students, subjects)
        st.dataframe(frame, use_container_width=True, hide_index=True)
        _download_csv("Export filtered attendance", frame, "attendance_records.csv")
        ids = {f"{row.get('id')} · {row.get('timestamp')} · student {row.get('student_id')}": row for row in filtered}
        label = st.selectbox("Record to correct", list(ids), key="attendance_correction_record")
        selected = ids[label]
        corrected = st.selectbox("Correct status", ["Present", "Absent"], index=0 if selected.get("is_present") else 1, key="attendance_correction_status")
        with st.form("attendance_correction_form"):
            st.warning(f"This will change record {selected.get('id')} to {corrected.lower()}.")
            confirm = st.checkbox("I confirm this attendance correction.")
            saved = st.form_submit_button("Apply correction", type="primary")
        if saved:
            if not confirm:
                st.error("Confirm the correction before saving.")
            else:
                _run_action(lambda: service.correct_attendance(selected["id"], corrected == "Present"), "Attendance corrected.")
    else:
        st.info("No attendance records match these filters.")


def _enrollments(subjects, students):
    st.subheader("Enrollment management")
    if not subjects or not students:
        st.info("Add at least one student and one subject before managing enrollments.")
        return
    try:
        links = _enrollment_rows()
    except Exception as error:
        st.error("Enrollment data could not be loaded.")
        st.caption(_safe_error(error))
        return
    student_by_id = {str(row.get("student_id")): row for row in students}
    subject_by_id = {str(row.get("subject_id")): row for row in subjects}
    frame_rows = []
    for link in links:
        student, subject = student_by_id.get(str(link.get("student_id"))), subject_by_id.get(str(link.get("subject_id")))
        if student and subject:
            frame_rows.append({"Student": student.get("name"), "Student ID": student.get("student_id"),
                               "Subject": subject.get("name"), "Code": subject.get("subject_code"),
                               "Section": subject.get("section"), "Subject ID": subject.get("subject_id")})
    frame = pd.DataFrame(frame_rows)
    if frame.empty:
        st.info("No students are enrolled yet.")
    else:
        term = st.text_input("Search enrollments", key="enrollment_search").strip().lower()
        filtered = frame if not term else frame[frame.astype(str).apply(lambda c: c.str.lower().str.contains(term, na=False)).any(axis=1)]
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        _download_csv("Export enrollments", filtered, "student_enrollments.csv")

    subject_options = {f"{r.get('name')} · {r.get('section')} ({r.get('subject_code')})": r for r in subjects}
    student_options = {f"{r.get('name')} · {r.get('student_id')}": r for r in students}
    with st.form("enrollment_manage_form"):
        subject_label = st.selectbox("Subject", list(subject_options))
        student_label = st.selectbox("Student", list(student_options))
        action = st.radio("Action", ["Enroll", "Remove enrollment"], horizontal=True)
        confirmed = st.checkbox("I confirm this enrollment change.")
        submit = st.form_submit_button("Save enrollment", type="primary")
    if submit:
        if not confirmed:
            st.error("Confirm the enrollment change before saving.")
        else:
            subject, student = subject_options[subject_label], student_options[student_label]
            _run_action(lambda: service.set_enrollment(student["student_id"], subject["subject_id"], action == "Enroll"),
                        "Enrollment saved." if action == "Enroll" else "Enrollment removed.")


def _reports(data):
    students, subjects = data["students"], data["subjects"]
    records = data["attendance"]
    st.caption("Attendance report · filter a date range and export the matching records.")
    date_range = st.date_input("Report date range", value=(date.today() - timedelta(days=29), date.today()), key="report_date_range")
    status = st.selectbox("Attendance status", ["All", "Present", "Absent"], key="report_status")
    student_ids = ["All students", *[f"{r.get('name')} · {r.get('student_id')}" for r in students]]
    selected_student = st.selectbox("Student", student_ids, key="report_student")
    filtered = []
    selected_id = selected_student.rsplit(" · ", 1)[-1] if selected_student != "All students" else None
    for row in records:
        stamp = str(row.get("timestamp") or "")[:10]
        if date_range and len(date_range) == 2 and not date_range[0].isoformat() <= stamp <= date_range[1].isoformat():
            continue
        if selected_id is not None and str(row.get("student_id")) != selected_id:
            continue
        if status == "Present" and not row.get("is_present"):
            continue
        if status == "Absent" and row.get("is_present"):
            continue
        filtered.append(row)
    frame = _attendance_frame(filtered, students, subjects)
    present = sum(bool(row.get("is_present")) for row in filtered)
    a, b, c = st.columns(3)
    a.metric("Matching records", len(filtered))
    b.metric("Present", present)
    c.metric("Absent", len(filtered) - present)
    if frame.empty:
        st.info("No attendance records match this report.")
    else:
        st.dataframe(frame, use_container_width=True, hide_index=True)
        _download_csv("Download attendance report", frame, "attendance_report.csv")


def _account_management(admin):
    is_root = service.is_env_admin()
    st.subheader("Administrator accounts")
    st.caption("Root administrator credentials are managed in the .env file. Additional database-backed administrators can be added by the root admin.")

    if is_root:
        st.success("👑 **Root Administrator (.env)**: You have full permissions to add new administrators and delete administrator accounts.")
    else:
        st.info("🔒 **Standard Administrator**: Only the root administrator defined in the `.env` file has permission to add or delete administrator accounts.")

    st.info(f"Current session: {admin.get('name', 'Administrator')} ({admin.get('username', 'configured admin')})")
    try:
        account_data = service.admin_accounts()
        accounts = account_data["rows"]
        supports_status = account_data["status_supported"]
    except Exception as error:
        st.error("Database-backed admin accounts are unavailable. Apply the admin table migration and verify Supabase access.")
        st.caption(_safe_error(error))
        return
    if accounts:
        account_rows = ([{**row, "Status": "🟢 Active" if row.get("is_active", True) else "⚪ Inactive"}
                         for row in accounts] if supports_status else accounts)
        st.dataframe(pd.DataFrame(account_rows).drop(columns=["is_active"], errors="ignore"),
                     use_container_width=True, hide_index=True)
    else:
        st.info("No database-backed admin accounts exist. The configured environment account remains available.")

    labels = {f"{row.get('username')} · {row.get('admin_id')}": row for row in accounts}

    if is_root:
        options = ["New admin", *labels.keys()]
    else:
        options = list(labels.keys()) if labels else ["No editable accounts"]

    selection = st.selectbox("Select admin account", options, key="admin_account_select")
    current = labels.get(selection, {}) if selection != "New admin" else {}

    if not is_root and selection == "No editable accounts":
        return

    with st.form("admin_account_form"):
        st.markdown("##### " + ("Add new administrator" if selection == "New admin" else f"Edit admin: {current.get('name', current.get('username', ''))}"))
        name = st.text_input("Name", value=current.get("name", ""))
        username = st.text_input("Username", value=current.get("username", ""))
        password = st.text_input("Set or reset password", type="password", help="Leave blank to keep the current password." if selection != "New admin" else "Enter a strong password (at least 12 characters).")
        active = st.checkbox("Account active", value=bool(current.get("is_active", True))) if supports_status else None
        saved = st.form_submit_button("Save admin account", type="primary")

    if saved:
        _run_action(lambda: service.save_admin(current.get("admin_id"), name, username, password, active), "Admin account saved.")

    # Delete admin option — ONLY available to root (.env) admin and for database admins
    if is_root and current.get("admin_id") and str(current.get("admin_id")) != "env-admin":
        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("##### ⚠️ Danger Zone")
            st.caption(f"Permanently remove administrator **{current.get('username')}** ({current.get('name')}).")
            delete_key = f"confirm_delete_admin_{current['admin_id']}"
            if not st.session_state.get(delete_key):
                if st.button("Delete this admin account", key=f"btn_delete_admin_{current['admin_id']}", type="secondary", icon=":material/delete:"):
                    st.session_state[delete_key] = True
                    st.rerun()
            else:
                st.warning(f"Are you sure you want to permanently delete **{current.get('username')}**? This action cannot be undone.")
                col_yes, col_no = st.columns(2)
                if col_yes.button("Confirm Delete", key=f"confirm_yes_admin_{current['admin_id']}", type="primary"):
                    st.session_state.pop(delete_key, None)
                    _run_action(lambda: service.delete_admin(current["admin_id"]), f"Admin account '{current.get('username')}' deleted.")
                if col_no.button("Cancel", key=f"confirm_no_admin_{current['admin_id']}"):
                    st.session_state.pop(delete_key, None)
                    st.rerun()


def _system_status(data):
    from src.database.config import get_secret

    st.subheader("Connection and schema status")
    st.success("Supabase database queries succeeded for the dashboard tables.")
    capabilities = data.get("capabilities", {})
    checks = [
        ("Student account status", capabilities.get("student_status", False)),
        ("Teacher account status", capabilities.get("teacher_status", False)),
        ("Teacher phone contact", capabilities.get("teacher_phone", False)),
    ]
    try:
        admin_data = service.admin_accounts()
        checks.append(("Admin account status", admin_data["status_supported"]))
        st.success("Available · Database-backed admin accounts")
        admin_table_ready = True
    except Exception as error:
        st.error("Unavailable · Database-backed admin accounts")
        st.caption(_safe_error(error))
        admin_table_ready = False
        checks.append(("Admin account status", False))
    st.dataframe(pd.DataFrame([{"Capability": label, "Status": "Ready" if ready else "Migration needed"}
                               for label, ready in checks]), width="stretch", hide_index=True)
    configured = [(label, bool(get_secret(secret_key))) for label, secret_key in (
        ("Supabase URL", "SUPABASE_URL"), ("Supabase API key", "SUPABASE_KEY"),
        ("Admin password hash", "ADMIN_PASSWORD_HASH"))]
    st.caption("Configuration · " + " · ".join(f"{label}: {'configured' if ready else 'missing'}" for label, ready in configured))
    schema_fields_ready = all(ready for _, ready in checks) and admin_table_ready
    if schema_fields_ready:
        st.info("Required admin fields and admin table are reachable. Migration indexes and duplicate checks cannot be verified through the public table API.")
    else:
        missing_fields = [label for label, ready in checks if not ready]
        st.warning(f"Migration pending for: {', '.join(missing_fields)}. Apply the reviewed SQL migration in Supabase to enable these fields.")
    st.caption("The public REST API does not expose migration history or database index definitions. These checks confirm fields only; they do not certify that the complete SQL migration or its uniqueness constraints have been applied.")
    with st.expander("Review migration changes before applying"):
        st.markdown("`20261025_admin_dashboard.sql` adds student and teacher account status fields, teacher phone contact, and the admin status field; creates or upgrades the admin table; and adds uniqueness checks for usernames, enrollments, and attendance session keys. It does not delete existing rows. It stops if conflicting usernames, enrollment pairs, or attendance session keys would violate new indexes.")
        st.markdown("For the missing columns shown above, run `migrations/20261026_admin_dashboard_schema_refresh.sql` in the SQL Editor of the same Supabase project configured in this app. It adds only the missing account fields and refreshes the PostgREST schema cache. The app does not run schema migrations automatically.")
        st.code("""alter table public.students add column if not exists is_active boolean not null default true;
alter table public.teachers add column if not exists is_active boolean not null default true;
alter table public.teachers add column if not exists phone_number text;
alter table public.admins add column if not exists is_active boolean not null default true;
notify pgrst, 'reload schema';""", language="sql")


if __name__ == "__main__":
    admin_screen()
