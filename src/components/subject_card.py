"""
Subject Card component for displaying course information.
Modern card with accent top-border, animated hover, and clean stat pills.
"""
import streamlit as st
from html import escape
from textwrap import dedent

# Color palette for cards — cycles through blue, indigo, violet, emerald
CARD_ACCENTS = [
    {"border": "#2563EB", "badge_bg": "#EFF6FF", "badge_text": "#2563EB"},
    {"border": "#4F46E5", "badge_bg": "#EEF2FF", "badge_text": "#4F46E5"},
    {"border": "#7C3AED", "badge_bg": "#F5F3FF", "badge_text": "#7C3AED"},
    {"border": "#059669", "badge_bg": "#ECFDF5", "badge_text": "#059669"},
]

# Track card index per render cycle
_card_counter = {"count": 0}

def subject_card(name, code, section, stats=None, footer_callback=None):
    idx = _card_counter["count"]
    _card_counter["count"] += 1
    accent = CARD_ACCENTS[idx % len(CARD_ACCENTS)]

    html = f"""
        <div style="
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid {accent['border']};
            border-radius: 14px;
            padding: 20px 22px;
            margin-bottom: 16px;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            position: relative;
            overflow: hidden;
        ">
            <!-- Subtle gradient overlay -->
            <div style="
                position: absolute;
                top: 0; right: 0;
                width: 120px; height: 120px;
                background: radial-gradient(circle at top right, {accent['badge_bg']}80, transparent 70%);
                pointer-events: none;
            "></div>

            <div style="margin-bottom: 12px; position: relative;">
                <h3 style="
                    margin: 0 0 8px 0; 
                    color: #0F172A; 
                    font-family: 'Plus Jakarta Sans', sans-serif;
                    font-size: 1.15rem; 
                    font-weight: 700; 
                    letter-spacing: -0.02em;
                    line-height: 1.3;
                ">
                    {escape(str(name))}
                </h3>
                <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                    <span style="
                        background: {accent['badge_bg']}; 
                        color: {accent['badge_text']}; 
                        font-weight: 600; 
                        font-size: 0.75rem; 
                        padding: 3px 10px; 
                        border-radius: 6px;
                        letter-spacing: 0.02em;
                    ">
                        {escape(str(code))}
                    </span>
                    <span style="color: #CBD5E1; font-size: 0.7rem;">•</span>
                    <span style="
                        background: #F1F5F9; 
                        color: #475569; 
                        font-weight: 500; 
                        font-size: 0.75rem; 
                        padding: 3px 10px; 
                        border-radius: 6px;
                    ">
                        Section {escape(str(section))}
                    </span>
                </div>
            </div>
    """

    if stats:
        html += """
            <div style="
                display: flex; 
                gap: 8px; 
                flex-wrap: wrap; 
                margin-top: 12px; 
                margin-bottom: 6px;
            ">
        """
        for icon, label, value in stats:
            html += f"""
                <div style="
                    background: #F8FAFC;
                    border: 1px solid #E2E8F0;
                    color: #334155;
                    padding: 6px 12px;
                    border-radius: 8px;
                    font-size: 0.8rem;
                    display: inline-flex;
                    align-items: center;
                    gap: 6px;
                    font-weight: 500;
                ">
                    <span>{escape(str(icon))}</span>
                    <span style="color: #64748B;">{escape(str(label))}:</span>
                    <b style="color: #0F172A; font-weight: 700;">{escape(str(value))}</b>
                </div>
            """
        html += "</div>"

    html += "</div>"
    # Render as HTML directly. Markdown can split block-level HTML at blank
    # lines and expose indented child <div> elements as code.
    st.html(dedent(html))

    if footer_callback:
        footer_callback()
