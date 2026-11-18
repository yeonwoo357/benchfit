import html
import os

import streamlit as st

LOGO_PATH = os.path.join(os.path.dirname(__file__), "assets", "logo.png")

PALETTE = {
    "ink": "#0B0B0C",
    "muted": "#5B5B63",
    "surface": "#F7F7F9",
    "border": "#E7E7EA",
    "accent": "#C5D927",  # brand lime, from logo
    "yellow": "#E5E654",
    "rose": "#BF8E87",
    "blush": "#D8C9C7",
}

VERDICT_COLORS = {
    "Below benchmark": ("#FCE4E4", "#B3261E"),
    "Within benchmark": ("#FFF4DE", "#8A5B00"),
    "Above benchmark": ("#E3F6E9", "#1E7B3C"),
    "Estimated (general benchmark)": ("#F2F6D6", "#5C6B12"),
    "No benchmark available": ("#F0F0F2", "#5B5B63"),
}

CONFIDENCE_COLORS = {
    "High": ("#E3F6E9", "#1E7B3C"),
    "Medium": ("#FFF4DE", "#8A5B00"),
    "Low": ("#F0F0F2", "#5B5B63"),
}


def inject_base_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Space Grotesk', 'Helvetica Neue', Helvetica, Arial, sans-serif;
        }

        #MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }

        .block-container { padding-top: 1.5rem; max-width: 880px; }
        html, body, [class*="css"] { line-height: 1.6; }

        h1, h2, h3 { font-weight: 700 !important; letter-spacing: -0.02em; color: #0B0B0C; line-height: 1.25; }
        h3 { margin-top: 2.4rem !important; margin-bottom: 1rem !important; }

        .bf-hero { position: relative; padding: 0.5rem 0 1.75rem 0; text-align: center; }
        .bf-hero-mark {
            width: 10px; height: 10px; background: #0B0B0C; display: inline-block; margin-bottom: 0.9rem;
        }
        .bf-subtitle {
            font-size: 0.92rem; color: #5B5B63; max-width: 600px; margin: 0 auto 0 auto;
            line-height: 1.65; text-align: center;
        }

        .bf-hr { border-top: 1px solid #0B0B0C; margin: 1.25rem 0 1.5rem 0; }

        /* center the brand logo -- its wrapper chain shrinks to fit the image instead
           of stretching to the row, so force the chain to full width first */
        div[data-testid="stFullScreenFrame"] > div { width: 100% !important; }
        div[data-testid="stImage"] { display: flex !important; justify-content: center; width: 100% !important; }

        .bf-card { background: #FFFFFF; border: 1px solid #E0E0E0; border-radius: 0; padding: 1.5rem; margin-bottom: 1rem; }

        div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] {
            gap: 0.5rem;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) {
            border-radius: 0 !important; border-color: #E0E0E0 !important;
            padding: 0.25rem 0.25rem; margin-bottom: 0.6rem;
        }

        .bf-gate {
            border: 1px solid #0B0B0C; border-radius: 0; padding: 1.1rem 1.4rem;
            background: #FFFFFF; margin-bottom: 1.25rem; line-height: 1.6;
        }
        .bf-gate b { color: #0B0B0C; }

        .bf-metric-name { font-size: 1.02rem; font-weight: 700; color: #0B0B0C; margin-bottom: 0.1rem; }

        .bf-badge {
            display: inline-block; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.04em;
            text-transform: uppercase; border-radius: 0; padding: 0.2rem 0.55rem;
        }

        button[kind="primary"], button[kind="primaryFormSubmit"] {
            border-radius: 0 !important; font-weight: 500 !important; border: 1px solid #0B0B0C !important;
            background: #0B0B0C !important; color: #FFFFFF !important; padding: 0.6rem 1.4rem !important;
        }
        button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover { background: #2A2A2E !important; }

        button[kind="secondary"], button[kind="secondaryFormSubmit"] {
            border-radius: 0 !important; font-weight: 500 !important;
            border: 1px solid #E0E0E0 !important; background: #FFFFFF !important; color: #0B0B0C !important;
            padding: 0.6rem 1.4rem !important;
        }
        button[kind="secondary"]:hover, button[kind="secondaryFormSubmit"]:hover { border-color: #0B0B0C !important; }
        button:disabled { opacity: 0.35 !important; cursor: not-allowed !important; }

        [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea, [data-testid="stSelectbox"] div[data-baseweb="select"] {
            border-radius: 0 !important;
        }

        section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #0B0B0C; }

        .bf-context-chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.5rem 0 1.25rem 0; }
        .bf-chip {
            font-size: 0.78rem; font-weight: 500; color: #5B5B63; background: #FFFFFF;
            border: 1px solid #E0E0E0; border-radius: 0; padding: 0.3rem 0.8rem;
        }

        .bf-exec-summary {
            border-top: 1px solid #0B0B0C; border-bottom: 1px solid #0B0B0C; background: #FFFFFF; padding: 1.1rem 1.4rem;
            border-radius: 0; margin-bottom: 1.5rem; line-height: 1.7;
        }
        .bf-exec-summary b { color: #0B0B0C; }

        .bf-stat-row {
            display: flex; border: 1px solid #0B0B0C; border-radius: 0; overflow: hidden;
            margin-bottom: 1.5rem; flex-wrap: wrap;
        }
        .bf-stat-tile {
            flex: 1; min-width: 120px; padding: 1.25rem 1rem; border-right: 1px solid #E0E0E0;
        }
        .bf-stat-tile:last-child { border-right: none; }
        .bf-stat-number { font-size: 2rem; font-weight: 700; color: #0B0B0C; line-height: 1; }
        .bf-stat-label {
            font-size: 0.74rem; color: #5B5B63; margin-top: 0.45rem; text-transform: uppercase;
            letter-spacing: 0.04em; line-height: 1.3;
        }

        .bf-report-table { width: 100%; border-collapse: collapse; font-size: 0.92rem; margin-bottom: 1.5rem; }
        .bf-report-table th {
            text-align: left; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em;
            text-transform: uppercase; color: #5B5B63; padding: 0.6rem 0.75rem; border-bottom: 1.5px solid #0B0B0C;
        }
        .bf-report-table td { padding: 0.85rem 0.75rem; border-bottom: 1px solid #E0E0E0; vertical-align: top; line-height: 1.5; }

        .bf-rec-list { margin: 0; padding-left: 1.2rem; line-height: 1.85; }
        .bf-rec-list li { margin-bottom: 0.4rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero():
    st.image(LOGO_PATH, width=300, output_format="PNG")
    st.markdown(
        """
        <div class="bf-hero" style="padding-top: 0.75rem;">
            <span class="bf-hero-mark"></span>
            <div class="bf-subtitle">
                AI researches a sourced benchmark for your exact context, you review and approve
                it, then it scores your results against it — a fast, defensible answer for
                marketers who don't have years of channel experience to eyeball what "good"
                looks like.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def verdict_badge(verdict):
    bg, fg = VERDICT_COLORS.get(verdict, VERDICT_COLORS["No benchmark available"])
    return f'<span class="bf-badge" style="background:{bg};color:{fg};">{html.escape(str(verdict))}</span>'


def confidence_badge(confidence):
    bg, fg = CONFIDENCE_COLORS.get(confidence, CONFIDENCE_COLORS["Low"])
    label = html.escape(str(confidence)) if confidence else "Low"
    return f'<span class="bf-badge" style="background:{bg};color:{fg};">{label} confidence</span>'
