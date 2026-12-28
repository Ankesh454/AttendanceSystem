"""
Footer components for SnapShot Class with subtle, refined styling.
"""
import streamlit as st

def footer_home():
    st.markdown("""
        <div style="
            margin-top: 4rem; 
            margin-bottom: 2rem; 
            border-top: 1px solid #E2E8F0; 
            padding-top: 1.5rem; 
            text-align: center;
        ">
            <div style="
                display: inline-flex;
                align-items: center;
                gap: 12px;
                color: #94A3B8;
                font-size: 0.8rem;
                font-weight: 500;
                letter-spacing: 0.01em;
            ">
                <span style="font-weight: 700; color: #475569;">SnapShot Class</span>
                <span style="color: #CBD5E1;">·</span>
                <span>AI Biometric Attendance</span>
                <span style="color: #CBD5E1;">·</span>
                <span>© 2027 SnapShot Class</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

def footer_dashboard():
    st.markdown("""
        <div style="
            margin-top: 3rem; 
            margin-bottom: 1.5rem; 
            border-top: 1px solid #E2E8F0; 
            padding-top: 1.25rem; 
            text-align: center;
        ">
            <div style="
                display: inline-flex;
                align-items: center;
                gap: 10px;
                color: #94A3B8;
                font-size: 0.78rem;
                font-weight: 500;
                letter-spacing: 0.01em;
            ">
                <span style="font-weight: 700; color: #475569;">SnapShot Class</span>
                <span style="color: #CBD5E1;">·</span>
                <span>Institutional Portal</span>
                <span style="color: #CBD5E1;">·</span>
                <span>v1.0</span>
            </div>
        </div>
    """, unsafe_allow_html=True)