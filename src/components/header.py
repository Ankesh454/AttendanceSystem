"""
Header components for SnapShot Class with modern typography and visual hierarchy.
Premium branding with SVG camera icon and smooth animations.
"""
import streamlit as st

def header_home():
    st.markdown("""
        <div class="animate-fade-in-up" style="
            display: flex; 
            flex-direction: column; 
            align-items: center; 
            justify-content: center; 
            margin-bottom: 2.5rem; 
            margin-top: 1.5rem;
            text-align: center;
        ">
            <div style="
                width: 78px;
                height: 78px;
                background: linear-gradient(135deg, #2563EB 0%, #4F46E5 50%, #7C3AED 100%);
                border-radius: 22px;
                display: flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 12px 32px -4px rgba(37, 99, 235, 0.35), 
                             0 0 0 1px rgba(37, 99, 235, 0.1);
                margin-bottom: 1.25rem;
                animation: pulse-glow 3s ease-in-out infinite;
            ">
                <svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"></path>
                    <circle cx="12" cy="13" r="3"></circle>
                </svg>
            </div>
            <h1 style="
                margin: 0; 
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-size: 2.75rem; 
                font-weight: 800; 
                color: #0F172A; 
                letter-spacing: -0.04em;
                line-height: 1.1;
            ">
                SnapShot <span style="background: linear-gradient(135deg, #2563EB, #7C3AED); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">Class</span>
            </h1>
            <p style="
                margin: 8px 0 0 0; 
                color: #64748B; 
                font-size: 1.05rem; 
                font-weight: 500;
                letter-spacing: -0.005em;
            ">
                AI-Powered Smart Attendance Platform
            </p>
            <div style="
                display: flex;
                align-items: center;
                gap: 6px;
                margin-top: 12px;
                padding: 5px 14px;
                background: #F0FDF4;
                border: 1px solid #BBF7D0;
                border-radius: 20px;
                font-size: 0.75rem;
                color: #166534;
                font-weight: 600;
            ">
                <span style="width:7px;height:7px;background:#22C55E;border-radius:50%;display:inline-block;"></span>
                System Online
            </div>
        </div>
    """, unsafe_allow_html=True)

def header_dashboard():
    st.markdown("""
        <div class="animate-fade-in" style="
            display: flex; 
            align-items: center; 
            gap: 14px; 
            margin-bottom: 0.5rem;
        ">
            <div style="
                width: 46px;
                height: 46px;
                background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%);
                border-radius: 14px;
                display: flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 4px 14px rgba(37, 99, 235, 0.25);
                flex-shrink: 0;
            ">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"></path>
                    <circle cx="12" cy="13" r="3"></circle>
                </svg>
            </div>
            <div>
                <div style="
                    font-family: 'Plus Jakarta Sans', sans-serif; 
                    font-size: 1.3rem; 
                    font-weight: 800; 
                    color: #0F172A; 
                    line-height: 1.15; 
                    letter-spacing: -0.025em;
                ">
                    SnapShot <span style="color: #2563EB;">Class</span>
                </div>
                <div style="
                    font-size: 0.78rem; 
                    font-weight: 500; 
                    color: #64748B;
                    letter-spacing: 0.01em;
                ">
                    Smart Attendance System
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)