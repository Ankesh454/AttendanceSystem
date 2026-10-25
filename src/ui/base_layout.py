"""
Modern Design System & Layout Styles for SnapShot Class
Centralized styling for a clean, professional, premium educational SaaS aesthetic.
"""
import streamlit as st

def style_background_home():
    st.markdown("""
        <style>
            .stApp {
                min-height: 100vh;
                background: 
                    radial-gradient(ellipse at 0% 0%, rgba(99, 102, 241, 0.08) 0%, transparent 50%),
                    radial-gradient(ellipse at 100% 0%, rgba(37, 99, 235, 0.06) 0%, transparent 50%),
                    radial-gradient(ellipse at 50% 100%, rgba(168, 85, 247, 0.05) 0%, transparent 50%),
                    #F8FAFC !important;
                position: relative;
            }
        </style>
    """, unsafe_allow_html=True)

def style_background_dashboard():
    st.markdown("""
        <style>
            .stApp {
                min-height: 100vh;
                background: #F1F5F9 !important;
                position: relative;
            }
        </style>
    """, unsafe_allow_html=True)

def style_base_layout():
    st.markdown("""
        <style>
            /* ================================================
               GOOGLE FONTS — Typography & Material Symbols
               ================================================ */
            @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@300;400;500;600;700&family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=swap');

            /* ================================================
               CSS VARIABLES — Design Tokens
               ================================================ */
            :root {
                --color-primary: #2563EB;
                --color-primary-dark: #1D4ED8;
                --color-primary-light: #3B82F6;
                --color-primary-subtle: #EFF6FF;
                --color-secondary: #4F46E5;
                --color-secondary-dark: #4338CA;
                --color-secondary-subtle: #EEF2FF;
                --color-text-primary: #0F172A;
                --color-text-secondary: #334155;
                --color-text-muted: #64748B;
                --color-text-subtle: #94A3B8;
                --color-bg-white: #FFFFFF;
                --color-bg-light: #F8FAFC;
                --color-bg-alt: #F1F5F9;
                --color-border: #E2E8F0;
                --color-border-light: #F1F5F9;
                --color-success: #10B981;
                --color-warning: #F59E0B;
                --color-error: #EF4444;
                --radius-sm: 8px;
                --radius-md: 12px;
                --radius-lg: 16px;
                --radius-xl: 20px;
                --shadow-xs: 0 1px 2px rgba(0,0,0,0.04);
                --shadow-sm: 0 2px 8px rgba(15,23,42,0.04);
                --shadow-md: 0 4px 16px rgba(15,23,42,0.06);
                --shadow-lg: 0 8px 30px rgba(15,23,42,0.08);
                --shadow-xl: 0 16px 48px rgba(15,23,42,0.1);
                --transition-fast: 0.15s cubic-bezier(0.4, 0, 0.2, 1);
                --transition-normal: 0.25s cubic-bezier(0.4, 0, 0.2, 1);
                --transition-smooth: 0.35s cubic-bezier(0.4, 0, 0.2, 1);
            }

            /* ================================================
               RESET & GLOBAL TYPOGRAPHY
               ================================================ */
            html, body, .stApp {
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
                color: var(--color-text-secondary);
                letter-spacing: -0.01em;
                -webkit-font-smoothing: antialiased;
                -moz-osx-font-smoothing: grayscale;
            }

            /* Streamlit renders :material/...: button icons itself. Avoid
               overriding its icon font: a missing external font exposes names. */

            /* Hide Streamlit default chrome */
            #MainMenu, footer, header {
                visibility: hidden !important;
                height: 0 !important;
            }

            .block-container {
                max-width: 1100px !important;
                padding: 1.75rem 2rem 3rem 2rem !important;
            }

            @media (max-width: 700px) {
                .block-container {
                    padding: 1rem 1rem 2rem 1rem !important;
                }
            }

            /* ================================================
               HEADINGS — Plus Jakarta Sans
               ================================================ */
            h1 {
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-weight: 800 !important;
                font-size: 2rem !important;
                line-height: 1.2 !important;
                color: var(--color-text-primary) !important;
                letter-spacing: -0.035em !important;
                margin-bottom: 0.25rem !important;
            }

            h2 {
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-weight: 700 !important;
                font-size: 1.5rem !important;
                line-height: 1.25 !important;
                color: var(--color-text-primary) !important;
                letter-spacing: -0.025em !important;
                margin-top: 0.25rem !important;
                margin-bottom: 0.5rem !important;
            }

            h3 {
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-weight: 600 !important;
                font-size: 1.15rem !important;
                line-height: 1.3 !important;
                color: var(--color-text-primary) !important;
                letter-spacing: -0.015em !important;
            }

            h4, p, label {
                font-family: 'Inter', sans-serif !important;
                color: var(--color-text-secondary);
            }

            /* ================================================
               FORM INPUTS & FIELDS
               ================================================ */
            input, select, textarea {
                background-color: var(--color-bg-white) !important;
                border: 1.5px solid var(--color-border) !important;
                border-radius: var(--radius-md) !important;
                color: var(--color-text-primary) !important;
                font-size: 0.9rem !important;
                font-family: 'Inter', sans-serif !important;
                padding: 10px 14px !important;
                box-shadow: var(--shadow-xs) !important;
                transition: border-color var(--transition-fast), box-shadow var(--transition-fast) !important;
            }

            input:focus, select:focus, textarea:focus {
                border-color: var(--color-primary) !important;
                box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
                outline: none !important;
            }

            input::placeholder {
                color: var(--color-text-subtle) !important;
                opacity: 1 !important;
            }

            div[data-testid="stTextInput"] label,
            div[data-testid="stSelectbox"] label,
            div[data-testid="stCameraInput"] label,
            div[data-testid="stAudioInput"] label,
            div[data-testid="stFileUploader"] label {
                font-size: 0.8rem !important;
                font-weight: 600 !important;
                color: var(--color-text-secondary) !important;
                margin-bottom: 0.3rem !important;
                text-transform: uppercase !important;
                letter-spacing: 0.04em !important;
            }

            /* ================================================
               BUTTONS — Refined with Micro-Animations
               ================================================ */
            div.stButton > button {
                border-radius: var(--radius-md) !important;
                font-family: 'Inter', sans-serif !important;
                font-weight: 600 !important;
                font-size: 0.875rem !important;
                padding: 0 20px !important;
                height: 42px !important;
                border: 1.5px solid transparent !important;
                transition: all var(--transition-normal) !important;
                display: inline-flex !important;
                align-items: center !important;
                justify-content: center !important;
                gap: 8px !important;
                cursor: pointer !important;
                position: relative !important;
                overflow: hidden !important;
            }

            div.stButton > button [data-testid="stIconMaterial"] {
                font-size: 1.15rem !important;
                line-height: 1 !important;
            }

            div.stButton > button:hover {
                transform: translateY(-1px) !important;
            }

            div.stButton > button:active {
                transform: translateY(0px) scale(0.98) !important;
            }

            /* Primary Button */
            div.stButton > button[kind="primary"],
            div.stButton > button[data-testid="stBaseButton-primary"] {
                background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-dark) 100%) !important;
                color: #FFFFFF !important;
                box-shadow: 0 2px 10px rgba(37, 99, 235, 0.3) !important;
                border: none !important;
            }

            /* Streamlit button labels are nested elements. The global
               paragraph color below otherwise overrides the button color. */
            div.stButton > button[kind="primary"] *,
            div.stButton > button[data-testid="stBaseButton-primary"] * {
                color: #FFFFFF !important;
            }

            div.stButton > button[kind="primary"]:hover,
            div.stButton > button[data-testid="stBaseButton-primary"]:hover {
                background: linear-gradient(135deg, var(--color-primary-light) 0%, var(--color-primary) 100%) !important;
                box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35) !important;
            }

            /* Secondary Button */
            div.stButton > button[kind="secondary"],
            div.stButton > button[data-testid="stBaseButton-secondary"] {
                background: var(--color-bg-white) !important;
                color: var(--color-text-primary) !important;
                border: 1.5px solid var(--color-border) !important;
                box-shadow: var(--shadow-xs) !important;
            }

            div.stButton > button[kind="secondary"] *,
            div.stButton > button[data-testid="stBaseButton-secondary"] * {
                color: var(--color-text-primary) !important;
            }

            div.stButton > button[kind="secondary"]:hover,
            div.stButton > button[data-testid="stBaseButton-secondary"]:hover {
                background: var(--color-bg-light) !important;
                border-color: #CBD5E1 !important;
                box-shadow: var(--shadow-sm) !important;
            }

            /* Tertiary Button */
            div.stButton > button[kind="tertiary"],
            div.stButton > button[data-testid="stBaseButton-tertiary"] {
                background: var(--color-bg-alt) !important;
                color: var(--color-text-muted) !important;
                border: 1.5px solid var(--color-border) !important;
            }

            div.stButton > button[kind="tertiary"] *,
            div.stButton > button[data-testid="stBaseButton-tertiary"] * {
                color: var(--color-text-muted) !important;
            }

            div.stButton > button[kind="tertiary"]:hover,
            div.stButton > button[data-testid="stBaseButton-tertiary"]:hover {
                background: var(--color-border) !important;
                color: var(--color-text-primary) !important;
            }

            /* ================================================
               DIVIDERS
               ================================================ */
            hr {
                border: none !important;
                border-top: 1px solid var(--color-border) !important;
                margin: 1.5rem 0 !important;
            }

            /* ================================================
               DIALOGS / MODALS
               ================================================ */
            [data-testid="stDialog"] {
                background-color: rgba(15, 23, 42, 0.45) !important;
                backdrop-filter: blur(6px) !important;
            }

            [data-testid="stDialog"] > div {
                background: var(--color-bg-white) !important;
                border-radius: var(--radius-xl) !important;
                box-shadow: var(--shadow-xl) !important;
                border: 1px solid var(--color-border) !important;
                padding: 1.75rem !important;
            }

            [data-testid="stDialog"] h2,
            [data-testid="stDialog"] h3 {
                color: var(--color-text-primary) !important;
            }

            /* ================================================
               ALERTS / BANNERS
               ================================================ */
            div[data-testid="stAlert"] {
                border-radius: var(--radius-md) !important;
                padding: 12px 16px !important;
                font-size: 0.875rem !important;
                border: 1px solid transparent !important;
            }

            /* ================================================
               CAMERA & MEDIA INPUTS
               ================================================ */
            div[data-testid="stCameraInput"] {
                border: 2px dashed var(--color-border) !important;
                border-radius: var(--radius-lg) !important;
                overflow: hidden !important;
                background: var(--color-bg-white) !important;
                box-shadow: var(--shadow-sm) !important;
                transition: border-color var(--transition-fast) !important;
            }

            div[data-testid="stCameraInput"]:hover {
                border-color: var(--color-primary) !important;
            }

            /* ================================================
               SPINNER
               ================================================ */
            div[data-testid="stSpinner"],
            div[data-testid="stSpinner"] p,
            div[data-testid="stSpinner"] span {
                color: var(--color-primary) !important;
                font-weight: 600 !important;
                font-size: 0.95rem !important;
            }

            /* ================================================
               TABLES & DATAFRAMES
               ================================================ */
            div[data-testid="stDataFrame"] {
                border: 1px solid var(--color-border) !important;
                border-radius: var(--radius-lg) !important;
                overflow: hidden !important;
                box-shadow: var(--shadow-sm) !important;
            }

            /* ================================================
               CONTAINERS WITH BORDERS
               ================================================ */
            div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
                border-radius: var(--radius-lg) !important;
                border: 1px solid var(--color-border) !important;
                background: var(--color-bg-white) !important;
                box-shadow: var(--shadow-sm) !important;
            }

            /* ================================================
               SCROLLBAR
               ================================================ */
            ::-webkit-scrollbar {
                width: 6px;
                height: 6px;
            }
            ::-webkit-scrollbar-track {
                background: transparent;
            }
            ::-webkit-scrollbar-thumb {
                background: #CBD5E1;
                border-radius: 3px;
            }
            ::-webkit-scrollbar-thumb:hover {
                background: #94A3B8;
            }

            /* ================================================
               ANIMATIONS
               ================================================ */
            @keyframes fadeInUp {
                from { opacity: 0; transform: translateY(16px); }
                to { opacity: 1; transform: translateY(0); }
            }

            @keyframes fadeIn {
                from { opacity: 0; }
                to { opacity: 1; }
            }

            @keyframes shimmer {
                0% { background-position: -200% 0; }
                100% { background-position: 200% 0; }
            }

            @keyframes pulse-glow {
                0%, 100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.2); }
                50% { box-shadow: 0 0 0 8px rgba(37, 99, 235, 0); }
            }

            .animate-fade-in-up {
                animation: fadeInUp 0.5s ease-out forwards;
            }

            .animate-fade-in {
                animation: fadeIn 0.4s ease-out forwards;
            }

            /* ================================================
               TOAST NOTIFICATIONS
               ================================================ */
            div[data-testid="stToast"] {
                border-radius: var(--radius-md) !important;
                box-shadow: var(--shadow-lg) !important;
            }

            /* ================================================
               CODE BLOCKS
               ================================================ */
            code {
                background: var(--color-bg-alt) !important;
                border: 1px solid var(--color-border) !important;
                border-radius: 6px !important;
                padding: 2px 6px !important;
                font-size: 0.8rem !important;
                color: var(--color-primary) !important;
            }

            /* ================================================
               IMAGE CONTAINERS
               ================================================ */
            div[data-testid="stImage"] {
                border-radius: var(--radius-md) !important;
                overflow: hidden !important;
            }
        </style>
    """, unsafe_allow_html=True)
