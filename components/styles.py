"""Premium, reference-inspired styling for the Streamlit workspace."""

import streamlit as st


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            color-scheme: light;
            --ink: #17243a;
            --muted: #758196;
            --blue: #2678e8;
            --blue-dark: #1c66c4;
            --line: #e5eaf2;
            --surface: #ffffff;
            --canvas: #f7f9fc;
            --navy: #0b1730;
            --navy-light: #102447;
            --pale-blue: #f7f9fc;
        }
        html, body, [class*="css"] {
            font-family: Inter, ui-sans-serif, -apple-system, BlinkMacSystemFont,
                "Segoe UI", sans-serif;
        }
        .stApp, [data-testid="stAppViewContainer"] {
            background: var(--canvas);
            color: var(--ink);
        }
        .block-container {
            max-width: 1180px;
            padding: 0 2.2rem 1.4rem;
        }
        [data-testid="stSidebar"] {
            width: 300px !important;
            min-width: 300px !important;
            background: #fff;
            border-right: 1px solid var(--line);
        }
        [data-testid="stSidebar"] > div:first-child {
            padding: 1.25rem 1rem 1.5rem;
        }
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: .68rem;
        }
        [data-testid="stSidebar"] hr {
            margin: .55rem 0;
            border-color: var(--line);
        }
        .assistant-topbar {
            position: fixed;
            z-index: 1000000;
            top: 0;
            right: 0;
            left: 0;
            display: flex;
            align-items: center;
            gap: 1.1rem;
            height: 66px;
            padding: 0 2rem;
            color: #fff;
            background: linear-gradient(105deg, var(--navy) 0%, #102447 70%, #102447 100%);
            box-shadow: 0 3px 14px rgba(8, 26, 58, .12);
        }
        .assistant-topbar::after {
            position: absolute;
            z-index: 0;
            top: 0;
            right: 0;
            width: 38%;
            height: 100%;
            background:
                radial-gradient(ellipse at 68% 115%, rgba(38,120,232,.4), transparent 58%),
                linear-gradient(145deg, transparent 48%, rgba(38,120,232,.16) 49%, transparent 50%),
                linear-gradient(160deg, transparent 56%, rgba(38,120,232,.12) 57%, transparent 58%);
            content: "";
            pointer-events: none;
        }
        .topbar-brand, .topbar-divider, .topbar-description, .topbar-account {
            position: relative;
            z-index: 1;
        }
        .assistant-topbar-spacer {
            height: 66px;
        }
        .topbar-brand {
            display: flex;
            align-items: center;
            gap: .72rem;
            flex: 0 0 auto;
        }
        .topbar-brand strong {
            color: #fff;
            font-size: .99rem;
            font-weight: 680;
            letter-spacing: -.025em;
            white-space: nowrap;
        }
        .topbar-mark, .hero-mark {
            display: grid;
            place-items: center;
            flex: 0 0 auto;
        }
        .topbar-mark {
            width: 36px;
            height: 36px;
            border: 1px solid rgba(255,255,255,.19);
            border-radius: 11px;
            background: rgba(255,255,255,.08);
        }
        .topbar-mark svg {
            width: 26px;
            height: 26px;
            fill: none;
            stroke: #8ebcff;
            stroke-width: 2.4;
            stroke-linecap: round;
            stroke-linejoin: round;
        }
        .topbar-divider {
            width: 1px;
            height: 25px;
            background: rgba(255,255,255,.18);
        }
        .topbar-description {
            overflow: hidden;
            margin: 0;
            color: #b5c3d9;
            font-size: .83rem;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .topbar-account {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-left: auto;
        }
        .gemini-status {
            display: inline-flex;
            align-items: center;
            gap: .46rem;
            color: #c4d2e7;
            font-size: .76rem;
            white-space: nowrap;
        }
        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #40d6a0;
            box-shadow: 0 0 0 3px rgba(64,214,160,.13);
        }
        .gemini-status.needs-setup .status-dot {
            background: #f3bb59;
            box-shadow: 0 0 0 3px rgba(243,187,89,.13);
        }
        .gemini-status.is-configured .status-dot {
            background: #f3bb59;
            box-shadow: 0 0 0 3px rgba(243,187,89,.13);
        }
        .gemini-status.is-unavailable .status-dot {
            background: #ff7777;
            box-shadow: 0 0 0 3px rgba(255,119,119,.13);
        }
        .account-mark {
            position: relative;
            display: block;
            overflow: hidden;
            width: 34px;
            height: 34px;
            border: 1px solid rgba(255,255,255,.2);
            border-radius: 50%;
            background: #23395f;
        }
        .account-head {
            position: absolute;
            top: 7px;
            left: 12px;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #b9c9e2;
        }
        .account-shoulders {
            position: absolute;
            bottom: -5px;
            left: 6px;
            width: 22px;
            height: 18px;
            border-radius: 12px 12px 6px 6px;
            background: #b9c9e2;
        }
        .assistant-hero {
            position: relative;
            overflow: hidden;
            display: flex;
            align-items: center;
            min-height: 116px;
            box-sizing: border-box;
            padding: 1.35rem 1.75rem;
            border: 1px solid rgba(135,184,255,.2);
            border-radius: 15px;
            background:
                radial-gradient(ellipse at 88% 55%, rgba(38,120,232,.48), transparent 28%),
                radial-gradient(ellipse at 70% 120%, rgba(20,68,139,.55), transparent 48%),
                linear-gradient(110deg, #0b1730 4%, #102447 68%, #102447 100%);
            box-shadow: 0 8px 24px rgba(11,23,48,.11);
        }
        .hero-mark {
            width: 54px;
            height: 54px;
            border: 1px solid #d6e5fc;
            border-radius: 15px;
            background: #fff;
            box-shadow: 0 3px 10px rgba(26, 76, 144, .06);
        }
        .hero-mark svg {
            width: 38px;
            height: 38px;
            fill: none;
            stroke: #357ce0;
            stroke-width: 2.3;
            stroke-linecap: round;
            stroke-linejoin: round;
        }
        .hero-copy h1 {
            margin: 0 0 .36rem;
            color: #fff;
            font-size: clamp(1.35rem, 2.5vw, 1.85rem);
            font-weight: 730;
            letter-spacing: -.045em;
            line-height: 1.2;
        }
        .hero-copy p {
            margin: 0;
            color: #d3deef;
            font-size: .9rem;
            line-height: 1.5;
        }
        .hero-accent {
            position: absolute;
            bottom: 1.1rem;
            left: 1.75rem;
            width: 42px;
            height: 3px;
            border-radius: 3px;
            background: #56b5ff;
            box-shadow: 0 0 14px rgba(86,181,255,.35);
        }
        .brand-lockup {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: .2rem .1rem 1rem;
            border-bottom: 1px solid var(--line);
            margin-bottom: .35rem;
        }
        .brand-mark {
            display: grid;
            place-items: center;
            width: 37px;
            height: 37px;
            flex: 0 0 37px;
            border-radius: 11px;
            color: #fff;
            background: var(--navy);
        }
        .brand-mark svg {
            width: 27px;
            height: 27px;
            fill: none;
            stroke: #8ebcff;
            stroke-width: 2.5;
            stroke-linecap: round;
            stroke-linejoin: round;
        }
        .brand-name {
            color: var(--ink);
            font-size: 13px;
            line-height: 1.25;
            font-weight: 730;
            letter-spacing: -.02em;
        }
        .brand-caption {
            margin-top: 3px;
            color: var(--muted);
            font-size: 10px;
        }
        [data-testid="stMetric"] {
            min-height: 74px;
            border-color: var(--line);
            border-radius: 13px;
            background: #fff;
            box-shadow: 0 3px 12px rgba(16,36,71,.035);
        }
        [data-testid="stMetricLabel"] {
            color: #596a84;
            font-size: .76rem;
            font-weight: 630;
        }
        [data-testid="stMetricValue"] {
            color: var(--ink);
            font-size: 1.38rem;
            font-weight: 740;
        }
        .st-key-suggestion_explain button,
        .st-key-suggestion_compare button,
        .st-key-suggestion_summarize button,
        .st-key-suggestion_practice button {
            min-height: 88px;
            padding: .8rem .9rem;
            border-color: #e2e8f1;
            border-radius: 12px;
            background: #fff;
            color: #17243a;
            text-align: left;
            white-space: pre-wrap;
            box-shadow: 0 3px 12px rgba(16,36,71,.035);
            transition: border-color .16s ease, box-shadow .16s ease,
                        transform .16s ease, background .16s ease;
        }
        .st-key-suggestion_explain button:hover,
        .st-key-suggestion_compare button:hover,
        .st-key-suggestion_summarize button:hover,
        .st-key-suggestion_practice button:hover {
            transform: translateY(-2px);
            border-color: #b7ccef;
            background: #fbfdff;
            box-shadow: 0 7px 18px rgba(16,36,71,.08);
        }
        .st-key-suggestion_explain button p:first-child,
        .st-key-suggestion_compare button p:first-child,
        .st-key-suggestion_summarize button p:first-child,
        .st-key-suggestion_practice button p:first-child {
            margin-bottom: .35rem;
            color: #17243a;
            font-size: .83rem;
            font-weight: 700;
        }
        .st-key-suggestion_explain button p:last-child,
        .st-key-suggestion_compare button p:last-child,
        .st-key-suggestion_summarize button p:last-child,
        .st-key-suggestion_practice button p:last-child {
            margin-bottom: 0;
            color: #758196;
            font-size: .72rem;
            line-height: 1.4;
        }
        .section-kicker {
            margin: .26rem 0 .05rem;
            color: #64738d;
            font-size: 10px;
            line-height: 1.3;
            font-weight: 750;
            letter-spacing: .12em;
            text-transform: uppercase;
        }
        [class*="st-key-source_sidebar"] details {
            border-color: var(--line);
            border-radius: 11px;
            background: #fff;
        }
        [class*="st-key-source_sidebar"] details summary {
            color: #1a2c4e;
            font-size: .85rem;
            font-weight: 650;
        }
        [class*="st-key-source_sidebar"] button {
            border-radius: 9px;
            font-weight: 620;
        }
        [class*="st-key-source_sidebar"] [data-testid="stFileUploader"] section {
            border: 1px dashed #c5d5eb;
            border-radius: 11px;
            background: #f8fbff;
        }
        [class*="st-key-source_sidebar"] [data-testid="stFileUploader"] section:hover {
            border-color: #84aef0;
            background: #f3f8ff;
        }
        [class*="st-key-source_sidebar"] [data-testid="stMetric"] {
            padding: .66rem .7rem;
            border: 1px solid var(--line);
            border-radius: 11px;
            background: #fff;
        }
        [class*="st-key-source_sidebar"] [data-testid="stMetricLabel"] {
            color: var(--muted);
            font-size: .7rem;
        }
        [class*="st-key-source_sidebar"] [data-testid="stMetricValue"] {
            color: var(--ink);
            font-size: 1.28rem;
            font-weight: 720;
        }
        [class*="st-key-source_sidebar"] [data-testid="stAlert"] {
            padding: .7rem .8rem;
            border-radius: 10px;
            font-size: .82rem;
        }
        [class*="st-key-source_sidebar"] [data-testid="stTextArea"] textarea,
        [class*="st-key-source_sidebar"] [data-testid="stSelectbox"] [role="combobox"],
        [class*="st-key-source_sidebar"] [data-testid="stMultiSelect"] [role="combobox"] {
            border-radius: 9px !important;
        }
        .source-card-name {
            overflow-wrap: anywhere;
            color: #14284c;
            font-size: .84rem;
            font-weight: 670;
            line-height: 1.4;
        }
        .source-card-meta {
            margin-top: .18rem;
            color: #71819a;
            font-size: .74rem;
            line-height: 1.4;
            overflow-wrap: anywhere;
        }
        .sidebar-ready-card {
            display: flex;
            gap: .7rem;
            align-items: flex-start;
            padding: .9rem;
            border: 1px solid #dce9fc;
            border-radius: 12px;
            margin-top: .35rem;
            background: #f4f8ff;
        }
        .sidebar-ready-icon {
            display: grid;
            place-items: center;
            flex: 0 0 28px;
            width: 28px;
            height: 28px;
            border-radius: 8px;
            color: #fff;
            background: var(--blue);
            font-size: 15px;
            font-weight: 700;
        }
        .sidebar-ready-title {
            margin: 0 0 .2rem;
            color: #18345e;
            font-size: .78rem;
            font-weight: 690;
        }
        .sidebar-ready-copy {
            margin: 0;
            color: #687b99;
            font-size: .71rem;
            line-height: 1.45;
        }
        [class*="st-key-user_bubble_"] {
            width: fit-content;
            max-width: min(78%, 700px);
            margin: .8rem 0 .8rem auto;
            padding: .75rem 1rem;
            border: 1px solid #d6e7ff;
            border-radius: 15px 15px 4px 15px;
            background: #edf5ff;
        }
        [class*="st-key-user_bubble_"] p {
            margin: 0;
            color: #13284a;
            font-size: .92rem;
            line-height: 1.6;
            overflow-wrap: anywhere;
        }
        [class*="st-key-assistant_response_"] {
            padding: .25rem .25rem .5rem;
            border: 1px solid #e4eaf3;
            border-radius: 14px;
            background: #fff;
            box-shadow: 0 3px 12px rgba(19, 40, 74, .035);
        }
        [class*="st-key-assistant_response_"] [data-testid="stMarkdownContainer"] {
            color: #172a49;
            font-size: .92rem;
            line-height: 1.72;
            overflow-wrap: anywhere;
        }
        [class*="st-key-assistant_response_"] [data-testid="stMarkdownContainer"] p {
            margin-bottom: .65rem;
        }
        [class*="st-key-assistant_response_"] [data-testid="stMarkdownContainer"] p:last-child {
            margin-bottom: 0;
        }
        [class*="st-key-assistant_response_"] [data-testid="stExpander"] {
            overflow: hidden;
            border: 1px solid #dfe8f5 !important;
            border-radius: 11px !important;
            background: #f9fbfe;
        }
        [class*="st-key-assistant_response_"] [data-testid="stExpander"] summary {
            color: #18345e;
            font-size: .84rem;
            font-weight: 680;
        }
        .source-reference-title {
            margin: 0 0 .25rem;
            color: #18345e;
            font-size: .83rem;
            font-weight: 690;
            overflow-wrap: anywhere;
        }
        .source-reference-meta {
            margin: 0;
            color: #64738d;
            font-size: .74rem;
            line-height: 1.45;
            overflow-wrap: anywhere;
        }
        .supporting-passage {
            padding: .62rem .75rem;
            border-left: 3px solid #87b6f8;
            border-radius: 0 8px 8px 0;
            margin-top: .55rem;
            background: #f4f8ff;
            color: #30425e;
            font-size: .79rem;
            line-height: 1.55;
            overflow-wrap: anywhere;
        }
        [class*="st-key-knowledge_question"] {
            z-index: 50;
        }
        [data-testid="stBottomBlockContainer"] {
            padding-bottom: 1.25rem !important;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"] {
            border: 1px solid #d3deef !important;
            border-radius: 13px !important;
            background: var(--navy) !important;
            box-shadow: 0 7px 24px rgba(8, 26, 58, .19) !important;
            transition: border-color .16s ease, box-shadow .16s ease;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"] > div {
            border-radius: 12px;
            background: var(--navy) !important;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"]:focus-within {
            border-color: #74a8f4 !important;
            box-shadow: 0 0 0 3px rgba(8,117,245,.14),
                        0 7px 24px rgba(8, 26, 58, .19) !important;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"] textarea {
            color: #fff !important;
            font-size: .92rem;
            line-height: 1.5;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"] textarea::placeholder {
            color: #bac8de !important;
            opacity: 1;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"] button {
            color: #fff !important;
            border-radius: 9px !important;
            background: var(--blue) !important;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInput"] button:hover {
            background: var(--blue-dark) !important;
        }
        [class*="st-key-knowledge_question"] [data-testid="stChatInputContainer"] {
            padding-top: .8rem !important;
            background: linear-gradient(180deg, rgba(255,255,255,0), #fff 30%) !important;
        }
        [data-testid="stExpander"] {
            overflow: hidden;
            border: 1px solid var(--line) !important;
            border-radius: 11px !important;
            background: #fff;
        }
        [data-testid="stExpander"] summary {
            color: #354158;
            font-size: .84rem;
            font-weight: 620;
        }
        div.stButton > button {
            min-height: 2.35rem;
            border: 1px solid #dfe6f0;
            border-radius: 9px;
            color: #344158;
            background: #fff;
            font-weight: 600;
            transition: border-color .15s ease, background .15s ease,
                        box-shadow .15s ease, transform .15s ease;
        }
        div.stButton > button:hover {
            border-color: #a9c5eb;
            color: var(--blue-dark);
            background: #f8fbff;
            box-shadow: 0 3px 10px rgba(8, 117, 245, .08);
        }
        div.stButton > button[kind="primary"] {
            color: #fff;
            border-color: var(--blue);
            background: var(--blue);
            font-weight: 670;
        }
        div.stButton > button[kind="primary"]:hover {
            color: #fff;
            border-color: var(--blue-dark);
            background: var(--blue-dark);
        }
        [data-testid="stTextArea"] textarea,
        [data-testid="stTextInput"] input,
        [data-testid="stSelectbox"] [role="combobox"],
        [data-testid="stMultiSelect"] [role="combobox"] {
            border-radius: 9px !important;
        }
        [data-testid="stAlert"] {
            border-radius: 11px;
        }
        .empty-chat-card {
            display: flex;
            align-items: center;
            gap: .85rem;
            max-width: 720px;
            padding: .85rem 1rem;
            border: 1px solid #e5eaf2;
            border-radius: 12px;
            margin: .85rem auto 1.1rem;
            background: rgba(255,255,255,.82);
        }
        .empty-chat-mark {
            display: grid;
            place-items: center;
            flex: 0 0 38px;
            width: 38px;
            height: 38px;
            border-radius: 11px;
            color: #357ce0;
            background: #eef5ff;
            font-size: 18px;
        }
        .empty-chat-title {
            margin: 0 0 .2rem;
            color: #18345e;
            font-size: .9rem;
            font-weight: 680;
        }
        .empty-chat-copy {
            margin: 0;
            color: #687b99;
            font-size: .8rem;
            line-height: 1.45;
        }
        @media (max-width: 900px) {
            .block-container { padding-right: 1.25rem; padding-left: 1.25rem; }
            .assistant-topbar { padding-right: 1.25rem; padding-left: 1.25rem; }
            .topbar-description { max-width: 31vw; }
            .assistant-hero { min-height: 108px; }
        }
        @media (max-width: 680px) {
            .block-container { padding-right: .8rem; padding-left: .8rem; }
            .assistant-topbar { height: 58px; gap: .7rem; padding: 0 .8rem; }
            .assistant-topbar-spacer { height: 58px; }
            .topbar-brand { gap: .5rem; }
            .topbar-brand strong { font-size: .82rem; }
            .topbar-mark { width: 31px; height: 31px; }
            .topbar-mark svg { width: 23px; height: 23px; }
            .topbar-divider, .topbar-description, .gemini-status { display: none; }
            .topbar-account { gap: .35rem; }
            .account-mark { width: 30px; height: 30px; }
            .assistant-hero { min-height: 106px; gap: .75rem; padding: 1rem; border-radius: 13px; }
            .hero-copy h1 { font-size: 1.26rem; }
            .hero-copy p { font-size: .79rem; }
            .hero-accent { left: 1rem; }
            [class*="st-key-user_bubble_"] { max-width: 90%; }
        }
        @media (max-height: 650px) and (min-width: 681px) {
            .assistant-hero { min-height: 100px; padding: 1rem 1.4rem; }
            .assistant-topbar-spacer { height: 58px; }
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                scroll-behavior: auto !important;
                transition-duration: .01ms !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
