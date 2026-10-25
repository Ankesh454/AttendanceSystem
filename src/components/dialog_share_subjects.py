import streamlit as st
import segno
import io

@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    app_domain = "https://Snap-Ai-Attendance.streamlit.app"
    join_url = f"{app_domain}?join-code={subject_code}"

    st.markdown(f"**Course:** {subject_name} • Code: `{subject_code}`")

    qr = segno.make(join_url)

    out = io.BytesIO()

    qr.save(out, kind='png', scale=10, border=1)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            "<div style='color: #0F172A; font-size: 16px; font-weight: 700; margin-bottom: 8px;'>Join Link</div>",
            unsafe_allow_html=True
        )
        st.code(join_url, language="text")
        st.code(subject_code, language="text")
        st.info("Share this link with your students to auto-enroll.")

    with col2:
        st.markdown(
            "<div style='color: #0F172A; font-size: 16px; font-weight: 700; margin-bottom: 8px;'>Scan QR to Join</div>",
            unsafe_allow_html=True
        )
        st.image(out.getvalue(), use_container_width=True, caption=f"QR Code for {subject_name}")