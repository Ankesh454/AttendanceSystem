"""
Home Screen: Role Selection for Student and Teacher Portals.
Modernized UI with clean cards, responsive layout, and refined typography.
"""
import streamlit as st
from src.components.header import header_home
from src.components.footer import footer_home
from src.ui.base_layout import style_base_layout, style_background_home

def home_screen():
    style_base_layout()
    style_background_home()

    header_home()

    # ── Page-Level Styles ──
    st.markdown("""
        <style>
        /* Role Selection Cards */
        div[data-testid="stColumn"]:has(.student-card-marker),
        div[data-testid="stColumn"]:has(.teacher-card-marker) {
            background: #FFFFFF !important;
            padding: 16px 24px !important;
            border-radius: 20px !important;
            border: 1px solid #E2E8F0 !important;
            box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.06) !important;
            transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1),
                        box-shadow 0.3s cubic-bezier(0.4, 0, 0.2, 1),
                        border-color 0.3s ease !important;
            min-height: 245px !important;
            position: relative !important;
            overflow: hidden !important;
        }

        /* Streamlit columns contain a separate vertical widget stack. Stretch
           that stack and use the button's widget wrapper as the flex footer. */
        div[data-testid="stColumn"]:has(.student-card-marker),
        div[data-testid="stColumn"]:has(.teacher-card-marker) {
            display: flex !important;
            flex-direction: column !important;
        }

        div[data-testid="stColumn"]:has(.student-card-marker) > div,
        div[data-testid="stColumn"]:has(.teacher-card-marker) > div {
            display: flex !important;
            flex: 1 1 auto !important;
            flex-direction: column !important;
        }

        div[data-testid="stColumn"]:has(.student-card-marker) [data-testid="stVerticalBlock"],
        div[data-testid="stColumn"]:has(.teacher-card-marker) [data-testid="stVerticalBlock"] {
            display: flex !important;
            flex: 1 1 auto !important;
            flex-direction: column !important;
            min-height: 245px !important;
        }

        div[data-testid="stColumn"]:has(.student-card-marker) [data-testid="stElementContainer"]:has(button),
        div[data-testid="stColumn"]:has(.teacher-card-marker) [data-testid="stElementContainer"]:has(button) {
            margin-top: auto !important;
            width: 100% !important;
        }

        div[data-testid="stColumn"]:has(.student-card-marker):hover {
            transform: translateY(-6px) !important;
            box-shadow: 0 16px 40px -6px rgba(37, 99, 235, 0.15) !important;
            border-color: rgba(37, 99, 235, 0.2) !important;
        }

        div[data-testid="stColumn"]:has(.teacher-card-marker):hover {
            transform: translateY(-6px) !important;
            box-shadow: 0 16px 40px -6px rgba(79, 70, 229, 0.15) !important;
            border-color: rgba(79, 70, 229, 0.2) !important;
        }

        /* Student Portal Button */
        div[data-testid="stColumn"]:has(.student-portal-button) button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.3) !important;
            font-size: 0.925rem !important;
            height: 40px !important;
            border-radius: 12px !important;
        }

        div[data-testid="stColumn"]:has(.student-portal-button) button[data-testid="stBaseButton-primary"]:hover {
            background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%) !important;
            box-shadow: 0 8px 24px rgba(37, 99, 235, 0.35) !important;
        }

        /* Teacher Portal Button */
        div[data-testid="stColumn"]:has(.teacher-card-marker) button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #4F46E5 0%, #4338CA 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            box-shadow: 0 4px 14px rgba(79, 70, 229, 0.3) !important;
            font-size: 0.925rem !important;
            height: 40px !important;
            border-radius: 12px !important;
        }

        div[data-testid="stColumn"]:has(.teacher-card-marker) button[data-testid="stBaseButton-primary"]:hover {
            background: linear-gradient(135deg, #6366F1 0%, #4F46E5 100%) !important;
            box-shadow: 0 8px 24px rgba(79, 70, 229, 0.35) !important;
        }

        .portal-badge {
            display: inline-block;
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 4px 12px;
            border-radius: 6px;
            margin-bottom: 14px;
        }

        .feature-list {
            display: flex;
            flex-direction: column;
            gap: 8px;
            margin-top: 4px;
            margin-bottom: 0;
        }

        .feature-item {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.82rem;
            color: #64748B;
            font-weight: 500;
        }

        .feature-dot {
            width: 5px;
            height: 5px;
            border-radius: 50%;
            flex-shrink: 0;
        }

        @media (max-width: 700px) {
            div[data-testid="stColumn"]:has(.student-card-marker),
            div[data-testid="stColumn"]:has(.teacher-card-marker) {
                min-height: 0 !important;
                padding: 16px 18px !important;
            }

            div[data-testid="stColumn"]:has(.student-card-marker) [data-testid="stVerticalBlock"],
            div[data-testid="stColumn"]:has(.teacher-card-marker) [data-testid="stVerticalBlock"] {
                min-height: 0 !important;
            }
        }
        </style>
    """, unsafe_allow_html=True)

    st.markdown("""
        <style>
        .block-container {
            padding-top: 0.5rem !important;
            padding-bottom: 0.5rem !important;
        }

        div[data-testid="stHorizontalBlock"]:has(.student-card-marker):has(.teacher-card-marker) {
            width: 100% !important;
            max-width: 900px !important;
            margin-left: auto !important;
            margin-right: auto !important;
        }

        @media (max-width: 700px) {
            div[data-testid="stHorizontalBlock"]:has(.student-card-marker):has(.teacher-card-marker) {
                max-width: 100% !important;
            }
        }

        @media (max-height: 800px) and (min-width: 701px) {
            div[data-testid="stColumn"]:has(.student-card-marker),
            div[data-testid="stColumn"]:has(.teacher-card-marker) {
                padding-top: 12px !important;
                padding-bottom: 12px !important;
                min-height: 220px !important;
            }
            div[data-testid="stColumn"]:has(.student-card-marker) [data-testid="stVerticalBlock"],
            div[data-testid="stColumn"]:has(.teacher-card-marker) [data-testid="stVerticalBlock"] {
                min-height: 220px !important;
            }
        }
        </style>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap='large')

    # ==========================
    # STUDENT PORTAL CARD
    # ==========================
    with col1:
        st.markdown('<div class="student-portal-button"></div>', unsafe_allow_html=True)
        st.markdown('<div class="student-card-marker"></div>', unsafe_allow_html=True)

        st.markdown("""
            <div class="animate-fade-in-up">
                <span class="portal-badge" style="background: #EFF6FF; color: #2563EB;">Student Portal</span>
                <h2 style="margin: 0; font-size: 1.3rem; font-weight: 800; color: #0F172A; letter-spacing: -0.025em; line-height: 1.2;">
                    I'm a <span style="color: #2563EB;">Student</span>
                </h2>
                <div class="feature-list" style="margin-top: 8px;">
                    <div class="feature-item">
                        <span class="feature-dot" style="background: #2563EB;"></span>
                        Sign in with biometric FaceID
                    </div>
                    <div class="feature-item">
                        <span class="feature-dot" style="background: #2563EB;"></span>
                        View enrolled subjects & attendance
                    </div>
                    <div class="feature-item">
                        <span class="feature-dot" style="background: #2563EB;"></span>
                        Join classes with QR codes
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.image("student.png", width=68)

        st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)

        if st.button('Enter Student Portal', type='primary', icon=':material/arrow_forward:', use_container_width=True):
            st.session_state['login_type'] = 'student'
            st.query_params['page'] = 'student'
            st.rerun()

    # ==========================
    # TEACHER PORTAL CARD
    # ==========================
    with col2:
        st.markdown('<div class="teacher-card-marker"></div>', unsafe_allow_html=True)

        st.markdown("""
            <div class="animate-fade-in-up" style="animation-delay: 0.1s;">
                <span class="portal-badge" style="background: #EEF2FF; color: #4F46E5;">Faculty Portal</span>
                <h2 style="margin: 0; font-size: 1.3rem; font-weight: 800; color: #0F172A; letter-spacing: -0.025em; line-height: 1.2;">
                    I'm a <span style="color: #4F46E5;">Teacher</span>
                </h2>
                <div class="feature-list" style="margin-top: 8px;">
                    <div class="feature-item">
                        <span class="feature-dot" style="background: #4F46E5;"></span>
                        Manage classes & subjects
                    </div>
                    <div class="feature-item">
                        <span class="feature-dot" style="background: #4F46E5;"></span>
                        AI multi-face recognition attendance
                    </div>
                    <div class="feature-item">
                        <span class="feature-dot" style="background: #4F46E5;"></span>
                        Export attendance reports
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.image("teacher.png", width=68)

        st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)

        if st.button('Enter Teacher Portal', type='primary', icon=':material/arrow_forward:', use_container_width=True):
            st.session_state['login_type'] = 'teacher'
            st.query_params['page'] = 'teacher'
            st.rerun()

    footer_home()
