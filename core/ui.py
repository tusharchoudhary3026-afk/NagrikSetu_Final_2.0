"""Shared NagrikSetu branding, user bar, and responsive Streamlit styles."""
import logging

import streamlit as st
from html import escape



def apply_demo_style():
    if st.session_state.get("_nagriksetu_style_rendered"):
        return
    st.markdown(
        """
        <style>
        :root {
            --ink: var(--text-color, #172B23);
            --muted: color-mix(in srgb, var(--text-color, #172B23) 78%, var(--background-color, #FFFFFF));
            --navy: var(--primary-color, #174C3C);
            --green: var(--primary-color, #326D57);
            --blue: var(--primary-color, #326D57);
            --teal: var(--primary-color, #237A52);
            --mint: rgba(50,109,87,.12);
            --sky: var(--background-color, #EEF1EF);
            --saffron: #F2B84B;
            --warning-background: rgba(242,184,75,.16);
            --danger: #B42318;
            --danger-background: rgba(180,35,24,.12);
            --success: var(--primary-color, #237A52);
            --success-background: rgba(35,122,82,.14);
            --neutral-background: var(--background-color, #EEF1EF);
            --line: rgba(127,143,132,.28);
            --paper: var(--secondary-background-color, #FFFFFF);
            --font-ui: Inter, "Noto Sans Devanagari", "Segoe UI", system-ui, sans-serif;
            --hero-gradient: var(--primary-color, #326D57);
        }
        html, body { font-family: var(--font-ui); }
        html { font-size: 16px; }
        .stApp {
            background: var(--background-color, #F7F8F6);
            color: var(--text-color, #172B23);
        }
        header[data-testid="stHeader"] { background: transparent; }
        .block-container { max-width: 1220px; padding: 1.25rem 1.5rem 3rem; }
        h1, h2, h3, h4 { color: var(--ink); letter-spacing: -.025em; }
        h1 { font-size: clamp(1.9rem, 4vw, 3rem); line-height: 1.12; }
        h2 { font-size: clamp(1.45rem, 3vw, 2rem); }
        p, li { color: var(--ink); line-height: 1.65; }
        [data-testid="stCaptionContainer"] p { color: var(--muted); }
        [data-testid="stMetric"] {
            background: var(--paper); border: 1px solid var(--line); border-radius: 16px;
            padding: 14px 18px; box-shadow: 0 5px 18px rgba(23,43,35,.05);
        }
        [data-testid="stMetricLabel"] { color: var(--muted); }
        [data-testid="stMetricValue"] { color: var(--ink); }
        [data-testid="stVerticalBlockBorderWrapper"] > div {
            background: var(--paper); border: 1px solid var(--line) !important;
            border-radius: 18px !important; box-shadow: 0 7px 22px rgba(16,37,59,.055);
            transition: transform .18s ease, box-shadow .18s ease;
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div:hover {
            transform: translateY(-2px); box-shadow: 0 12px 26px rgba(23,43,35,.09);
        }
        .stButton > button, .stPageLink > a, [data-testid="stFormSubmitButton"] button {
            min-height: 44px; padding: .55rem 1rem; border-radius: 12px !important;
            border: 1px solid var(--line) !important; font-weight: 650;
            background: var(--paper) !important; color: var(--ink) !important;
            font-family: var(--font-ui) !important;
            box-shadow: 0 3px 10px rgba(23,76,60,.07);
            transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease,
                filter .18s ease;
        }
        @media (hover: hover) and (pointer: fine) {
            .stButton > button:hover:not(:disabled), .stPageLink > a:hover,
            [data-testid="stFormSubmitButton"] button:hover:not(:disabled),
            [data-testid="stDownloadButton"] button:hover:not(:disabled),
            [data-testid="stSidebarNav"] a:hover {
                transform: translateY(-2px); border-color: var(--teal) !important;
                box-shadow: 0 0 0 3px rgba(35,122,82,.12),
                    0 0 22px rgba(35,122,82,.28), 0 8px 20px rgba(23,76,60,.16);
                filter: saturate(1.08);
            }
            [data-testid="stTextInputRootElement"]:hover,
            [data-testid="stTextAreaRootElement"]:hover,
            [data-testid="stSelectbox"] div:has(> [role="combobox"]):hover {
                border-color: rgba(35,122,82,.72) !important;
                box-shadow: 0 0 0 3px rgba(35,122,82,.10), 0 0 18px rgba(35,122,82,.16);
                transition: box-shadow .18s ease, border-color .18s ease;
            }
            [data-testid="stExpander"] summary:hover,
            [data-testid="stTabs"] button:hover,
            [role="radio"]:hover, [role="checkbox"]:hover,
            [role="option"]:hover {
                filter: drop-shadow(0 0 7px rgba(35,122,82,.24));
                transition: filter .18s ease;
            }
        }
        .stButton > button:active:not(:disabled),
        [data-testid="stFormSubmitButton"] button:active:not(:disabled),
        [data-testid="stDownloadButton"] button:active:not(:disabled) {
            transform: translateY(0) scale(.985);
            box-shadow: 0 0 0 2px rgba(35,122,82,.16), 0 3px 10px rgba(23,76,60,.12);
        }
        .stButton > button[kind="primary"],
        button[kind*="primary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="stFormSubmitButton"],
        [data-testid="stFormSubmitButton"] button[kind="primary"],
        [data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"],
        [data-testid="stFormSubmitButton"] button,
        button[data-testid="stFormSubmitButton"],
        .stFormSubmitButton button,
        form button[type="submit"],
        [data-testid="stFormSubmitButton"] button:not(:disabled),
        [data-testid="stBaseButton-primary"] {
            background: var(--primary-color, #326D57) !important;
            background-color: var(--primary-color, #326D57) !important; border: 0 !important; color: #fff !important;
            -webkit-text-fill-color: #fff !important;
        }
        .stButton > button[kind="primary"] *,
        button[kind*="primary"] *,
        [data-testid="stBaseButton-primary"] *,
        [data-testid="stFormSubmitButton"] *,
        [data-testid="stFormSubmitButton"] button[kind="primary"] *,
        [data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"] * { color: #fff !important; }
        button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible,
        [role="combobox"]:focus-visible {
            outline: 3px solid var(--primary-color, #326D57) !important; outline-offset: 3px !important;
            box-shadow: 0 0 0 2px #fff !important;
        }
        [data-testid="stTextInputRootElement"], [data-testid="stTextAreaRootElement"],
        [data-testid="stSelectbox"] div:has(> [role="combobox"]) {
            background: var(--paper) !important; border: 1px solid var(--line) !important;
            border-radius: 12px !important;
        }
        input, textarea, [role="combobox"] { color: var(--ink) !important; font-family: var(--font-ui); }
        input::placeholder, textarea::placeholder { color: var(--muted) !important; opacity: 1; }
        [data-testid="stIconMaterial"], .material-symbols-rounded, .material-icons {
            font-family: "Material Symbols Rounded", "Material Icons" !important;
            font-feature-settings: "liga" !important;
        }
        button[aria-label="Show password"], button[aria-label="Hide password"],
        [data-testid="stPasswordInput"] button {
            min-width: 2.75rem !important; overflow: hidden; color: transparent !important;
            -webkit-text-fill-color: transparent !important; font-size: 0 !important;
        }
        button[aria-label="Show password"]::after,
        button[aria-label="Hide password"]::after,
        [data-testid="stPasswordInput"] button::after {
            content: "◉"; color: var(--navy); -webkit-text-fill-color: var(--navy);
            font-size: 1rem; line-height: 1;
        }
        [data-testid="stFormSubmitButton"] button *,
        button[data-testid="stFormSubmitButton"] *,
        .stFormSubmitButton button *, form button[type="submit"] * {
            color: #fff !important; -webkit-text-fill-color: #fff !important;
        }
        [data-testid="stTextInputRootElement"]:has(input[type="password"]) [data-testid="stIconMaterial"] {
            font-size: 0 !important; line-height: 1 !important;
        }
        [data-testid="stTextInputRootElement"]:has(input[type="password"]) [data-testid="stIconMaterial"]::after {
            content: "◉"; font: 1.05rem/1 var(--font-ui); color: var(--navy);
        }
        [data-testid="stAlert"] { border-radius: 14px; }
        [data-testid="stAlert"] [data-testid="stMarkdownContainer"] { color: var(--ink); }
        [data-testid="stTabs"] button { min-height: 44px; font-weight: 650; color: var(--navy); }
        .nf-userbar {
            display: flex; align-items: center; gap: .55rem; color: var(--ink);
            font-size: .94rem; font-weight: 650; white-space: nowrap;
        }
        .nf-wordmark { color: var(--navy); font-size: 1.15rem; font-weight: 800; letter-spacing: -.03em; }
        .nf-role-pill {
            display: inline-flex; align-items: center; min-height: 28px; padding: 2px 11px;
            border-radius: 999px; background: var(--mint); color: var(--navy); font-size: .78rem;
            font-weight: 750; border: 1px solid var(--line);
        }
        .st-key-nf-page-hero {
            position: relative; overflow: hidden; border-radius: 22px; padding: clamp(24px, 4vw, 42px);
            color: #fff; background: var(--hero-gradient); box-shadow: 0 16px 36px rgba(23,76,60,.16);
            margin: 4px 0 24px;
        }
        .st-key-nf-page-hero h1 { color: #fff !important; font-size: clamp(2rem, 5vw, 3.2rem); margin: 0 0 12px; }
        .st-key-nf-page-hero [data-testid="stCaptionContainer"] p { color: #fff !important; max-width: 850px; font-size: 1.04rem; }
        .nf-eyebrow { color: rgba(255,255,255,.88); text-transform: uppercase; letter-spacing: .14em;
            font-size: .75rem; font-weight: 800; margin-bottom: 12px; }
        .nf-section-kicker { color: var(--blue); text-transform: uppercase; letter-spacing: .13em;
            font-size: .72rem; font-weight: 800; margin-bottom: 6px; }
        .nf-score { font-size: 1.65rem; font-weight: 800; color: var(--blue); line-height: 1.1; }
        .nf-muted { color: var(--muted); }
        [data-testid="stSidebarNav"] { background: transparent; gap: .25rem; }
        [data-testid="stSidebarNav"] a {
            min-height: 44px; padding: .45rem .75rem; border: 1px solid transparent;
            border-radius: 10px; font-weight: 650; color: var(--text-color, #172B23) !important;
            -webkit-text-fill-color: var(--text-color, #172B23) !important;
            transition: background .18s ease, color .18s ease, box-shadow .18s ease,
                border-color .18s ease, transform .18s ease;
        }
        [data-testid="stSidebarNav"] a span,
        [data-testid="stSidebarNav"] a p,
        [data-testid="stSidebarNav"] a div {
            color: var(--text-color, #172B23) !important;
            -webkit-text-fill-color: var(--text-color, #172B23) !important;
        }
        [data-testid="stSidebarNav"] a [data-testid="stIconMaterial"],
        [data-testid="stSidebarNav"] a svg,
        [data-testid="stSidebarNav"] a svg path {
            color: var(--primary-color, #326D57) !important;
            fill: var(--primary-color, #326D57) !important;
            -webkit-text-fill-color: var(--primary-color, #326D57) !important;
        }
        [data-testid="stSidebarNav"] a:hover {
            background: var(--mint); border-color: rgba(50,109,87,.24); color: var(--ink);
            box-shadow: 0 0 0 2px rgba(35,122,82,.08);
            transform: translateY(-1px);
        }
        [data-testid="stSidebarNav"] a[aria-current="page"] {
            background: var(--mint); border-color: rgba(50,109,87,.24);
            color: var(--text-color, #172B23) !important;
            -webkit-text-fill-color: var(--text-color, #172B23) !important;
            border-left: 3px solid var(--green);
        }
        header[data-testid="stHeader"] button[aria-label*="sidebar" i] {
            color: var(--primary-color, #326D57) !important;
            background: var(--mint) !important;
            border: 1px solid var(--line) !important;
            opacity: 1 !important;
            display: grid !important;
            place-items: center !important;
            font-size: 0 !important;
        }
        header[data-testid="stHeader"] button[aria-label*="sidebar" i] svg {
            display: none !important;
        }
        header[data-testid="stHeader"] button[aria-label*="sidebar" i]::after {
            content: "•••";
            color: #000 !important;
            -webkit-text-fill-color: #000 !important;
            font: 700 15px/1 Arial, sans-serif;
            letter-spacing: 1px;
            transform: translateY(-1px);
        }
        .st-key-resident-complaint-total [data-testid="stMetric"] {
            background: var(--paper);
            border-color: rgba(35,122,82,.22);
            box-shadow: 0 12px 28px rgba(23,76,60,.09);
        }
        .st-key-resident-complaint-total [data-testid="stMetricValue"] {
            color: var(--green); font-weight: 800;
        }
        .st-key-resident-primary-action a {
            min-height: 44px; border-radius: 12px; padding: .65rem 1rem;
            background: var(--mint) !important; color: var(--primary-color) !important;
            -webkit-text-fill-color: var(--primary-color) !important;
            border: 1px solid var(--primary-color) !important; font-weight: 700;
        }
        .st-key-resident-primary-action a * {
            color: var(--primary-color) !important;
            -webkit-text-fill-color: var(--primary-color) !important;
        }
        [data-testid="stSidebar"] { background: var(--secondary-background-color, #FFFFFF); border-right: 1px solid var(--line); }
        [data-testid="stExpander"] { background: var(--paper); border: 1px solid var(--line); border-radius: 14px; }
        @media (max-width: 1100px) {
            .block-container { padding: .75rem .85rem 2rem; }
            [data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: .8rem; }
            [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
                min-width: min(100%, 20rem) !important; flex: 1 1 100% !important;
            }
            [data-testid="stSidebarNav"] { max-width: 100%; overflow-x: visible; flex-wrap: wrap; }
            .st-key-nf-page-hero { border-radius: 18px; }
            .nf-userbar { white-space: normal; }
        }
        @media (max-width: 820px) {
            [data-testid="stHorizontalBlock"]:has(.nf-userbar) {
                display: grid !important;
                grid-template-columns: minmax(0, 1fr) auto;
                align-items: center;
                gap: .3rem .6rem !important;
                margin-top: 2.25rem;
            }
            [data-testid="stHorizontalBlock"]:has(.nf-userbar) > [data-testid="stColumn"] {
                width: auto !important;
                min-width: 0 !important;
                flex: none !important;
            }
            [data-testid="stHorizontalBlock"]:has(.nf-userbar) > [data-testid="stColumn"]:nth-child(1) {
                grid-column: 1;
                grid-row: 1;
            }
            [data-testid="stHorizontalBlock"]:has(.nf-userbar) > [data-testid="stColumn"]:nth-child(2) {
                grid-column: 1;
                grid-row: 2;
            }
            [data-testid="stHorizontalBlock"]:has(.nf-userbar) > [data-testid="stColumn"]:nth-child(3) {
                grid-column: 2;
                grid-row: 1 / span 2;
            }
            [data-testid="stHorizontalBlock"]:has(.nf-userbar) > [data-testid="stColumn"]:nth-child(3) button {
                width: auto !important;
                min-width: 5.5rem;
            }
            .nf-userbar { font-size: .88rem; }
            .nf-wordmark { font-size: 1rem; }
            .st-key-resident-primary-action [data-testid="stPageLink-Container"] a,
            .st-key-resident-primary-action a {
                width: 100%;
                min-height: 48px;
                justify-content: center;
                box-sizing: border-box;
            }
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.session_state["_nagriksetu_style_rendered"] = True


def render_userbar(user: dict | None = None):
    """Render one responsive signed-in bar per Streamlit rerun."""
    if st.session_state.get("_nagriksetu_userbar_rendered"):
        return
    user = user or st.session_state.get("authenticated_user")
    if not user:
        return
    apply_demo_style()
    left, right, signout = st.columns([5, 3.3, 1.2], vertical_alignment="center")
    with left:
        st.markdown('<div class="nf-userbar nf-wordmark">🧭 NagrikSetu</div>', unsafe_allow_html=True)
    with right:
        specific_role = (user.get("role") or "public").title()
        role = escape("Public" if user.get("role") == "public" else "Government")
        role_accessible = escape("Public account" if user.get("role") == "public"
                                 else f"Government account, {specific_role} role")
        display_name = escape(str(user.get("name", "User")))
        st.markdown(
            f'<div class="nf-userbar">{display_name} '
            f'<span class="nf-role-pill" aria-label="{role_accessible}">{role}</span></div>', unsafe_allow_html=True)
    with signout:
        if st.button("Sign out", key="nagriksetu_signout", width="stretch"):
            try:
                if getattr(st.user, "is_logged_in", False):
                    st.logout()
            except Exception:
                logging.getLogger(__name__).exception("Google sign-out failed")
                st.error("Google sign-out could not be completed. Please try again; your session remains active.")
                return
            from .auth import logout_session
            logout_session(st.session_state)
            st.rerun()
    st.divider()
    from .auth import demo_mode
    if demo_mode():
        st.warning("DEMO MODE · Synthetic accounts and simulated verification codes. No email or SMS is sent.",
                   icon="🧪")
    st.session_state["_nagriksetu_userbar_rendered"] = True


def render_hero(eyebrow: str, title: str, description: str):
    eyebrow = escape(str(eyebrow))
    with st.container(key="nf-page-hero"):
        st.markdown(f'<div class="nf-eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
        st.title(str(title))
        st.caption(str(description))


def require_permission(action: str):
    """Stop a page when no signed-in account has the required permission."""
    from .auth import authorize_user_action, refresh_session
    user = refresh_session(st.session_state)
    if not user:
        apply_demo_style()
        render_hero("Staff access", "Sign in to continue",
                    "This section is for authorized staff. Sign in from the NagrikSetu overview to continue.")
        st.info("This staff page requires a signed-in account. Return to NagrikSetu to sign in or create an account.")
        st.page_link("pages/0_Home.py", label="Go to NagrikSetu sign in", icon=":material/lock:")
        st.stop()
    try:
        user = authorize_user_action(user["id"], action)
    except PermissionError:
        apply_demo_style()
        render_hero("Staff access", "This page isn't available to your account",
                    f"Your {user.get('role', 'current')} role does not include this action.")
        st.page_link("pages/0_Home.py", label="Return to NagrikSetu", icon=":material/home:")
        st.stop()
    render_userbar(user)
    return user
