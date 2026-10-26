import streamlit as st

from src.screens.home_screen import home_screen
from src.screens.teacher_screen import teacher_screen
from src.screens.student_screen import student_screen
from src.components.dialog_auto_enroll import auto_enroll_dialog
from src.auth.session_tokens import verify_session_token
from src.database.db import get_student_by_id, get_teacher_by_id

import streamlit.components.v1 as components

def main():
    # Force reload on browser back/forward so Streamlit re-reads query params
    components.html("""
        <script>
            const parentWindow = window.parent;
            if (!parentWindow._popstateListenerAdded) {
                parentWindow._popstateListenerAdded = true;
                parentWindow.addEventListener('popstate', function() {
                    parentWindow.location.reload();
                });
            }
        </script>
    """, height=0)

    # -----------------------------------------
    # Query parameters select a public portal page; they do not authenticate a user.
    # -----------------------------------------

    param_page = st.query_params.get('page')
    param_role = st.query_params.get('role')
    param_uid = st.query_params.get('uid')
    param_auth = st.query_params.get('auth')

    # A public URL containing role/uid must never create an authenticated session.
    # Streamlit session state remains the authority for the current browser session.
    is_logged_in = st.session_state.get('is_logged_in', False)
    role = st.session_state.get('user_role')
    profile_key = {'student': 'student_data', 'teacher': 'teacher_data', 'admin': 'admin_data'}.get(role)
    has_valid_session = bool(
        is_logged_in
        and profile_key
        and st.session_state.get(profile_key)
    )

    if not has_valid_session and param_role in ('student', 'teacher', 'admin') and verify_session_token(param_auth, param_role, param_uid):
        try:
            if param_role == 'student':
                restored_profile = get_student_by_id(param_uid)
            elif param_role == 'teacher':
                restored_profile = get_teacher_by_id(param_uid)
            elif param_role == 'admin':
                from src.admin import service
                restored_profile = service.get_admin_by_id(param_uid)
            else:
                restored_profile = None
        except Exception:
            restored_profile = None

        if restored_profile:
            st.session_state['is_logged_in'] = True
            st.session_state['user_role'] = param_role
            if param_role == 'student':
                st.session_state['student_data'] = restored_profile
            elif param_role == 'teacher':
                st.session_state['teacher_data'] = restored_profile
            elif param_role == 'admin':
                st.session_state['admin_data'] = restored_profile
                st.session_state['login_type'] = 'admin'
            has_valid_session = True
            role = param_role

    if not has_valid_session:
        st.session_state['is_logged_in'] = False
        st.session_state['user_role'] = None
        st.session_state.pop('student_data', None)
        st.session_state.pop('teacher_data', None)
        st.session_state.pop('admin_data', None)
        for key in ('role', 'uid', 'auth'):
            if key in st.query_params:
                del st.query_params[key]

    # If URL specifies page (e.g. ?page=student or ?page=teacher), or if empty (home)
    if not has_valid_session:
        requested_page = param_page if param_page in ['student', 'teacher'] else param_role
        if requested_page in ['student', 'teacher']:
            st.session_state['login_type'] = requested_page
        else:
            # If user pressed browser Back to reach root "/" or unknown page
            st.session_state['login_type'] = None

    # -----------------------------------------
    # ROUTING
    # -----------------------------------------

    if has_valid_session and role == 'student':
        student_screen()

    elif has_valid_session and role == 'teacher':
        teacher_screen()

    elif has_valid_session and role == 'admin':
        from src.screens.admin_screen import admin_screen
        admin_screen()

    elif st.session_state.get('login_type') == 'student':
        student_screen()

    elif st.session_state.get('login_type') == 'teacher':
        teacher_screen()

    else:
        home_screen()

    # -----------------------------------------
    # AUTO ENROLL USING JOIN CODE
    # -----------------------------------------

    join_code = st.query_params.get('join-code')

    if join_code:

        # If user is not currently in student login,
        # send them to student login screen.

        if (
            st.session_state.get('user_role') is None
            and st.session_state.get('login_type') != 'student'
        ):

            st.session_state['login_type'] = 'student'
            st.rerun()

        # Only authenticated students can auto-enroll

        if (
            st.session_state.get('is_logged_in')
            and st.session_state.get('user_role') == 'student'
        ):

            auto_enroll_dialog(join_code)


def run_app():
    st.set_page_config(
        page_title="SnapShot Class - Making Attendance Faster.",
        page_icon="📸",
        layout="wide",
    )
    page = st.navigation(
        [
            st.Page(main, title="Home", default=True),
            st.Page("src/screens/admin_screen.py", title="Admin sign in", url_path="admin", visibility="hidden"),
        ],
        position="hidden",
    )
    page.run()


run_app()
