import streamlit as st
from src.database.db import create_attendance
import time

def show_attendance_results(df,logs):
    st.markdown("""
        <p style="color: #64748B; font-size: 0.9rem; margin: 0 0 12px 0;">
            Please review attendance before confirming
        </p>
    """, unsafe_allow_html=True)

    st.dataframe(df, hide_index=True, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        if st.button('Discard', use_container_width=True, icon=':material/close:'):
            st.session_state.voice_attendance_results = None
            st.session_state.attendance_images = []
            st.rerun()

    with col2:
        if st.button('Confirm & Save', use_container_width=True, type='primary', icon=':material/check:'):
            try:
                create_attendance(logs)
                st.toast("Attendance taken")
                st.session_state.attendance_images = []
                st.session_state.voice_attendance_results = None
                st.rerun()
            except Exception as e:
                st.error("Sync failed")


@st.dialog("Attendance Reports")
def attendance_result_dialog(df, logs):
    show_attendance_results(df,logs)