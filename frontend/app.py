
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import os
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

st.set_page_config(
    page_title="FraudShield Voice AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.html("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}
[data-testid="stMetric"] {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 18px;
}
[data-testid="stSidebar"] {
    border-right: 1px solid #E2E8F0;
}
.stButton > button {
    border-radius: 7px;
}
</style>
""")


st.html("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background: #F3F6FB;
    font-family: 'Inter', sans-serif;
}

/* Remove Streamlit branding */

[data-testid="stDeployButton"],
.stDeployButton,
[data-testid="stToolbarActions"],
#MainMenu,
footer {
    display: none !important;
}

[data-testid="stHeader"] {
    background: transparent !important;
    box-shadow: none !important;
}

[data-testid="stDecoration"] {
    display: none;
}

/* Main workspace */

.block-container {
    max-width: 1700px !important;
    padding: 2.5rem 2.5rem 3rem !important;
}

h1, h2, h3 {
    font-family: 'Inter', sans-serif !important;
    letter-spacing: -0.8px;
    color: #10243E;
}

/* Premium navy sidebar */

[data-testid="stSidebar"] {
    background: linear-gradient(
        175deg,
        #081B33 0%,
        #102D50 55%,
        #153D66 100%
    ) !important;
    border-right: none !important;
    box-shadow: 5px 0 25px rgba(8,27,51,0.08);
}

[data-testid="stSidebarContent"] {
    padding: 14px 12px;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #E5EDF8 !important;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.12);
}

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 8px;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    background: transparent;
    padding: 13px 14px;
    border-radius: 9px;
    border: 1px solid transparent;
    transition: all 0.2s ease;
    cursor: pointer;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(255,255,255,0.08);
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg,#27588D,#20486F);
    border: 1px solid #4176A9;
    box-shadow: 0 4px 14px rgba(0,0,0,0.12);
}

[data-testid="stSidebar"] button {
    background: rgba(255,255,255,0.06);
    color: white !important;
    border: 1px solid rgba(255,255,255,0.16);
    border-radius: 9px;
    min-height: 43px;
}

[data-testid="stSidebar"] button:hover {
    background: rgba(255,255,255,0.14);
    border-color: #7DA9D6;
}

/* Sidebar branding */

.fs-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 2px 18px;
}

.fs-brand-icon {
    background: linear-gradient(145deg,#4D91D9,#235C9D);
    border: 1px solid #72A7DC;
    border-radius: 13px;
    width: 46px;
    height: 46px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.fs-brand-name {
    color: #FFFFFF;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -0.7px;
}

.fs-brand-sub {
    color: #91AFCE;
    font-size: 11px;
    letter-spacing: 2px;
    margin-top: 3px;
}

.fs-nav-heading {
    font-size: 10px;
    color: #91AFCE;
    font-weight: 700;
    letter-spacing: 1.8px;
    margin: 12px 0;
}

/* Premium dashboard hero */

.fs-hero {
    position: relative;
    overflow: hidden;
    background: linear-gradient(
        115deg,#0B203C,#173F69,#28649A
    ) !important;
    padding: 38px !important;
    border-radius: 20px !important;
    border: 1px solid #39638D;
    box-shadow: 0 12px 30px rgba(16,43,78,0.15) !important;
}

.fs-hero::after {
    content: "";
    position: absolute;
    right: -70px;
    top: -100px;
    width: 350px;
    height: 350px;
    border: 45px solid rgba(255,255,255,0.035);
    border-radius: 50%;
    pointer-events: none;
}

.fs-hero h2 {
    font-size: 34px !important;
    font-weight: 800 !important;
    color: white !important;
}

/* KPI cards */

.fs-kpi {
    border: 1px solid #E1E8F0 !important;
    border-radius: 17px !important;
    padding: 24px !important;
    min-height: 185px !important;
    box-shadow: 0 5px 20px rgba(15,35,60,0.04) !important;
    transition: transform 0.2s, box-shadow 0.2s;
}

.fs-kpi:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 28px rgba(15,35,60,0.10) !important;
}

.fs-kpi-value {
    font-size: 39px !important;
    font-weight: 800 !important;
}

.fs-kpi-label {
    font-weight: 600 !important;
}

.fs-icon {
    padding: 12px !important;
    border-radius: 12px !important;
}

/* Charts and content panels */

[data-testid="stVerticalBlockBorderWrapper"] {
    border: 1px solid #E1E8F0 !important;
    border-radius: 17px !important;
    background: white;
    box-shadow: 0 5px 20px rgba(15,35,60,0.035);
}

[data-testid="stDataFrame"] {
    border: 1px solid #E1E8F0;
    border-radius: 12px;
    overflow: hidden;
}

[data-testid="stMetric"] {
    background: white;
    border-radius: 15px;
    padding: 22px;
    border: 1px solid #E1E8F0;
    box-shadow: 0 5px 15px rgba(15,35,60,0.04);
}

.stTextInput input,
.stSelectbox [data-baseweb="select"] > div {
    border-radius: 9px !important;
}

.stButton > button {
    border-radius: 9px !important;
    font-weight: 600 !important;
    transition: all 0.2s;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(110deg,#173B63,#28649A);
    border: none;
    color: white;
}

[data-testid="stForm"] {
    background: white;
    padding: 28px;
    border-radius: 18px;
    border: 1px solid #E1E8F0;
    box-shadow: 0 12px 35px rgba(15,35,60,0.06);
}

@media (max-width: 768px) {
    .block-container {
        padding: 1rem !important;
    }

    .fs-hero {
        padding: 24px !important;
    }

    .fs-hero h2 {
        font-size: 25px !important;
    }
}

</style>
""")


st.html("""
<style>

[data-testid="stSidebarContent"] {
    padding: 8px 12px !important;
}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.45rem !important;
}

[data-testid="stSidebar"] hr {
    margin: 10px 0 !important;
}

.fs-brand {
    padding: 4px 0 8px !important;
}

.fs-profile {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px;
    background: rgba(255,255,255,0.055);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 12px;
}

.fs-avatar {
    width: 40px;
    height: 40px;
    border-radius: 10px;
    background: #28588D;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 700;
    flex-shrink: 0;
}

.fs-profile-name {
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 600;
    text-transform: capitalize;
}

.fs-profile-role {
    color: #9CB8D6;
    font-size: 11px;
    margin-top: 3px;
}

.fs-nav-heading {
    margin: 6px 0 4px !important;
}

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 5px !important;
    width: 100%;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    width: 100% !important;
    box-sizing: border-box;
    padding: 11px 14px !important;
    min-height: 43px;
    margin: 0 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {
    display: none !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: #28588D !important;
    border-left: 3px solid #93C5FD !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:focus-within {
    outline: 2px solid #93C5FD;
}

.block-container {
    padding-top: 1.4rem !important;
}

.fs-hero {
    padding: 28px 32px !important;
    margin-bottom: 12px !important;
}

</style>
""")


st.html("""
<style>

/* Final FraudShield sidebar */

[data-testid="stSidebarContent"] {
    padding: 12px 14px !important;
}

[data-testid="stSidebarHeader"] {
    min-height: 40px !important;
    padding-top: 4px !important;
    padding-bottom: 4px !important;
}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.35rem !important;
}

.fs-brand {
    padding: 8px 0 10px !important;
    gap: 12px !important;
}

.fs-brand-icon {
    width: 46px !important;
    height: 46px !important;
    flex-shrink: 0;
    border-radius: 12px !important;
}

.fs-shield {
    width: 27px;
    height: 31px;
    background: #FFFFFF;
    color: #245B96;
    clip-path: polygon(
        50% 0%, 96% 17%, 88% 66%,
        50% 100%, 12% 66%, 4% 17%
    );
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 19px;
    font-weight: 800;
}

.fs-brand-name {
    font-size: 21px !important;
    font-weight: 800 !important;
}

.fs-brand-sub {
    font-size: 10px !important;
    letter-spacing: 2.4px !important;
}

.fs-profile {
    padding: 12px !important;
    margin: 2px 0 !important;
}

[data-testid="stSidebar"] hr {
    margin: 9px 0 !important;
}

[data-testid="stSidebar"] .stButton button {
    width: 100% !important;
    min-height: 43px !important;
    padding: 10px 13px !important;
    justify-content: flex-start !important;
    text-align: left !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 8px !important;
    box-shadow: none !important;
}

[data-testid="stSidebar"] .stButton button p {
    font-size: 13px !important;
    font-weight: 500 !important;
    color: #E5EDF8 !important;
}

[data-testid="stSidebar"] .stButton button:hover {
    background: rgba(255,255,255,0.08) !important;
    border-color: rgba(255,255,255,0.12) !important;
}

[data-testid="stSidebar"] .stButton button[kind="primary"] {
    background: linear-gradient(
        100deg,#28588D,#21496F
    ) !important;
    border: 1px solid #4778A8 !important;
    border-left: 3px solid #93C5FD !important;
}

[data-testid="stSidebar"] .stButton button:focus-visible {
    outline: 2px solid #93C5FD !important;
    outline-offset: 2px;
}

[data-testid="stSidebar"] .st-key-fs_signout button {
    justify-content: center !important;
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.16) !important;
    margin-top: 4px;
}

[data-testid="stSidebar"] .st-key-fs_signout button:hover {
    background: rgba(239,68,68,0.15) !important;
    border-color: rgba(248,113,113,0.5) !important;
}

</style>
""")


st.html("""
<style>
.fs-heading {
    display:flex;
    align-items:center;
    justify-content:space-between;
    flex-wrap:wrap;
    gap:12px;
    margin-bottom:24px;
}
.fs-heading h1 {
    font-size:30px;
    font-weight:800;
    margin:5px 0;
    padding:0;
    letter-spacing:-1.2px;
}
.fs-breadcrumb {
    font-size:11px;
    color:#64748B;
    letter-spacing:1.4px;
    font-weight:600;
}
.fs-date {
    background:white;
    border:1px solid #E2E8F0;
    padding:10px 16px;
    border-radius:9px;
    font-size:12px;
    color:#475569;
}
.fs-stat {
    background:white;
    border:1px solid #E1E8F0;
    border-radius:15px;
    padding:20px;
    min-height:150px;
    box-shadow:0 3px 12px #10243E06;
    transition:transform .2s,box-shadow .2s;
}
.fs-stat:hover {
    transform:translateY(-3px);
    box-shadow:0 8px 22px #10243E12;
}
.fs-stat-top {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:8px;
}
.fs-stat-label {
    font-size:12px;
    font-weight:600;
    color:#64748B;
}
.fs-stat-value {
    font-size:38px;
    font-weight:800;
    color:#10243E;
    letter-spacing:-1.5px;
    margin:12px 0 4px;
}
.fs-stat-note {
    font-size:11px;
    color:#64748B;
}
.fs-command {
    background:linear-gradient(120deg,#0B203C,#163F69);
    border:1px solid #31587E;
    border-radius:17px;
    padding:26px;
    margin:8px 0 18px;
    box-shadow:0 8px 24px #10243E12;
    color:white;
}
.fs-command-title {
    font-size:21px;
    font-weight:700;
    letter-spacing:-.5px;
}
.fs-command-sub {
    font-size:12px;
    color:#B8D0E8;
    margin-top:5px;
}
.fs-command-grid {
    display:grid;
    grid-template-columns:repeat(auto-fit,minmax(100px,1fr));
    gap:12px;
    margin:22px 0;
}
.fs-command-cell {
    background:#FFFFFF09;
    border:1px solid #FFFFFF18;
    border-radius:11px;
    padding:17px;
}
.fs-command-number {
    font-size:29px;
    font-weight:700;
    margin-top:8px;
}
.fs-command-label {
    font-size:12px;
    color:#B8D0E8;
}
.fs-track {
    height:8px;
    background:#FFFFFF18;
    border-radius:10px;
    overflow:hidden;
    margin-top:10px;
}
.fs-fill {
    height:100%;
    background:linear-gradient(90deg,#60A5FA,#6EE7B7);
    border-radius:10px;
}
.fs-queue {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:12px;
    padding:15px;
    border:1px solid #E2E8F0;
    background:#FFFFFF;
    border-radius:11px;
    margin-bottom:9px;
}
.fs-queue-name {
    font-size:14px;
    font-weight:650;
    color:#10243E;
}
.fs-queue-meta {
    font-size:11px;
    color:#64748B;
    margin-top:5px;
}
.fs-risk {
    padding:6px 10px;
    border-radius:6px;
    font-size:11px;
    font-weight:650;
    white-space:nowrap;
}
.fs-section-title {
    font-size:18px;
    font-weight:700;
    color:#10243E;
    letter-spacing:-.4px;
}
.fs-category-track {
    background:#EAF0F7;
    height:9px;
    border-radius:8px;
    overflow:hidden;
    margin:8px 0 16px;
}
div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stVerticalBlockBorderWrapper"] > div {
    border-radius:15px;
    background:#FFFFFF;
}

/* Prevent harsh screen dimming and flicker during sidebar reruns */
[data-testid="stAppViewContainer"] [data-stale="true"],
[data-testid="stElementContainer"][data-stale="true"],
[data-testid="stSidebar"] [data-stale="true"] {
    opacity: 1 !important;
    transition: none !important;
}

[data-testid="stMainBlockContainer"] {
    transition: none !important;
}
</style>
""")

if "token" not in st.session_state:
    st.session_state.token = None

if "user" not in st.session_state:
    st.session_state.user = None



def request_signout():
    st.session_state["_signout_requested"] = True


def logout():
    token = st.session_state.get("token")

    if token:
        try:
            response = requests.post(
                f"{API_URL}/api/auth/logout",
                headers={
                    "Authorization": f"Bearer {token}"
                },
                timeout=10
            )

            if response.status_code not in (200, 401):
                st.error("Sign out failed. Please try again.")
                st.stop()

        except requests.RequestException:
            st.error("Authentication service unavailable.")
            st.stop()

    st.session_state.clear()
    st.session_state["token"] = None
    st.session_state["user"] = None
    st.session_state["signed_out"] = True

    st.query_params.clear()
    st.rerun()


def api_request(endpoint, method="GET", payload=None):
    headers = {
        "Authorization": f"Bearer {st.session_state.token}"
    }

    try:
        response = requests.request(
            method,
            f"{API_URL}{endpoint}",
            headers=headers,
            json=payload,
            timeout=120
        )

        st.session_state["_last_api_status"] = response.status_code

        if response.status_code == 401:
            logout()

        if response.status_code == 404:
            return None

        if not response.ok:
            st.error(
                f"Request failed ({response.status_code})."
            )
            return None

        return response.json()

    except requests.RequestException:
        st.session_state["_last_api_status"] = None
        st.error("Unable to connect to the backend.")
        return None



def login_page():
    _, center, _ = st.columns([1, 1.3, 1])

    with center:
        st.markdown("## FraudShield Voice AI")
        st.caption("Banking Fraud Reporting and Assistance")

        st.link_button(
            "Sign In",
            os.getenv(
                "PUBLIC_LOGIN_URL",
                "http://localhost:8001/session/login"
            ),
            type="primary",
            use_container_width=True
        )

        st.caption("Authorized personnel only.")


def show_table(records):
    if not records:
        st.info("No records available.")
        return

    frame = pd.DataFrame(records)

    frame.columns = [
        column.replace("_", " ").title()
        for column in frame.columns
    ]

    st.dataframe(
        frame,
        use_container_width=True,
        hide_index=True
    )


def select_call(records, key):
    call_ids = [
        row["call_id"]
        for row in records
        if row.get("call_id")
    ]

    if not call_ids:
        return None

    return st.selectbox(
        "Select Call",
        call_ids,
        key=key
    )


def show_details(data, fields):
    for field, label in fields.items():
        value = data.get(field)

        if value is not None and value != "":
            st.markdown(f"**{label}**")
            st.write(value)




def overview():
    import altair as alt
    from html import escape
    from datetime import datetime

    today = datetime.now().strftime("%d %b %Y")

    st.html(f"""
    <div class="fs-heading">
        <div>
            <div class="fs-breadcrumb">WORKSPACE / OVERVIEW</div>
            <h1>Fraud Intelligence Center</h1>
            <div style="font-size:13px;color:#64748B">
                Incident monitoring and fraud operations
            </div>
        </div>
        <div class="fs-date">{today}</div>
    </div>
    """)

    with st.spinner("Loading dashboard overview..."):
        stats = api_request("/api/dashboard/stats")

        if stats is None:
            if st.session_state.get("_last_api_status") == 404:
                st.warning("Dashboard summary is currently unavailable.")
            return

        calls_data = api_request("/api/calls")
        investigation_data = api_request("/api/investigations")
        escalation_data = api_request("/api/escalations")

    calls = (calls_data or {}).get("calls", [])
    records = (investigation_data or {}).get("investigations", [])
    escalations = (escalation_data or {}).get("escalations", [])

    icons = {
        "phone": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2A19 19 0 0 1 2 4.2 2 2 0 0 1 4 2h3a2 2 0 0 1 2 1.7l.7 3.3-2 2a16 16 0 0 0 7.3 7.3l2-2 3.3.7a2 2 0 0 1 1.7 1.9z"/>',
        "file": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/>',
        "shield": '<path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z"/><path d="M12 8v5M12 16h.01"/>',
        "users": '<circle cx="9" cy="7" r="4"/><path d="M2 21v-3a7 7 0 0 1 14 0v3M17 3a4 4 0 0 1 0 8M18 14a6 6 0 0 1 4 6"/>'
    }

    metrics = [
        ("Voice Calls", "total_call_records",
         "Recorded conversations", "phone", "#2563EB", "#EFF6FF"),
        ("Complaints", "total_complaints",
         "Simulated registrations", "file", "#0F766E", "#ECFDF5"),
        ("High Risk Complaints", "high_risk_complaints",
         "High risk classification", "shield", "#DC2626", "#FEF2F2"),
        ("Pending Escalations", "pending_escalations",
         "Awaiting human review", "users", "#D97706", "#FFF7ED")
    ]

    for col, item in zip(st.columns(4), metrics):
        label, key, note, icon, color, bg = item
        raw = stats.get(key)
        value = f"{int(raw):,}" if raw is not None else "—"

        col.html(f"""
        <div class="fs-stat">
            <div class="fs-stat-top">
                <div class="fs-stat-label">{label}</div>
                <div style="background:{bg};color:{color};
                            padding:9px;border-radius:10px">
                    <svg width="21" height="21"
                         viewBox="0 0 24 24"
                         fill="none" stroke="currentColor"
                         stroke-width="1.7"
                         stroke-linecap="round"
                         stroke-linejoin="round">
                        {icons[icon]}
                    </svg>
                </div>
            </div>
            <div class="fs-stat-value">{value}</div>
            <div class="fs-stat-note">{note}</div>
        </div>
        """)

    st.write("")

    if calls_data is not None:
        statuses = [
            str(row.get("investigation_status") or "").lower()
            for row in calls
        ]

        completed = statuses.count("completed")
        pending = statuses.count("pending")
        processing = statuses.count("processing")
        failed = statuses.count("failed")

        total = completed + pending + processing + failed
        rate = completed / total * 100 if total else 0
        rate_label = f"{rate:.1f}%" if total else "N/A"

        cells = [
            ("Completed", completed, "#6EE7B7"),
            ("Processing", processing, "#93C5FD"),
            ("Pending", pending, "#FCD34D"),
            ("Failed", failed, "#FCA5A5")
        ]

        cell_html = "".join(
            f"""
            <div class="fs-command-cell">
                <div class="fs-command-label">{label}</div>
                <div class="fs-command-number"
                     style="color:{color}">{count:02d}</div>
            </div>
            """
            for label, count, color in cells
        )

        st.html(f"""
        <div class="fs-command">
            <div class="fs-command-title">
                Investigation Command Center
            </div>
            <div class="fs-command-sub">
                Processing status across loaded call records
            </div>
            <div class="fs-command-grid">
                {cell_html}
            </div>
            <div style="display:flex;justify-content:space-between;
                        font-size:12px;color:#D2E1F0">
                <span>Investigation completion rate</span>
                <strong>{rate_label}</strong>
            </div>
            <div class="fs-track">
                <div class="fs-fill" style="width:{rate:.2f}%"></div>
            </div>
            <div style="font-size:11px;color:#A9C5E1;margin-top:12px">
                {total} investigation jobs represented in
                {len(calls)} loaded calls
            </div>
        </div>
        """)

    with st.container(border=True):
        st.subheader("Priority Review Queue")
        st.caption("Pending high and critical risk escalations")

        priority = [
            row for row in escalations
            if str(row.get("status", "")).lower() == "pending"
            and row.get("risk_level") in ("Critical", "High")
        ]

        priority.sort(
            key=lambda row: row.get("risk_level") != "Critical"
        )

        investigation_map = {
            row.get("call_id"): row
            for row in records
        }

        if escalation_data is None:
            st.warning("Escalation data unavailable.")
        elif not priority:
            st.info("No priority escalations in the loaded records.")

        for row in priority[:5]:
            incident = investigation_map.get(row.get("call_id"), {})
            category = escape(str(
                incident.get("fraud_category") or "Fraud review"
            ))
            risk = escape(str(row.get("risk_level", "Unknown")))
            call_id = escape(str(row.get("call_id", "")))
            amount = incident.get("transaction_amount")
            amount_text = (
                f"₹{float(amount):,.2f}"
                if amount is not None else "Amount unavailable"
            )

            st.html(f"""
            <div class="fs-queue">
                <div style="background:#FEF2F2;color:#DC2626;
                            padding:11px;border-radius:9px">
                    <svg width="22" height="22"
                         viewBox="0 0 24 24"
                         fill="none" stroke="currentColor"
                         stroke-width="1.7">
                        {icons["shield"]}
                    </svg>
                </div>
                <div style="flex:1;min-width:0;overflow-wrap:anywhere">
                    <div class="fs-queue-name">{category}</div>
                    <div class="fs-queue-meta">
                        {amount_text} · Pending review
                    </div>
                    <div class="fs-queue-meta">{call_id}</div>
                </div>
                <div class="fs-risk"
                     style="background:#FEF2F2;color:#B91C1C">
                    {risk}
                </div>
            </div>
            """)

        if priority:
            st.caption(
                f"Showing {min(len(priority), 5)} of "
                f"{len(priority)} loaded priority escalations"
            )

    def distribution(raw):
        if isinstance(raw, dict):
            frame = pd.DataFrame(
                list(raw.items()), columns=["Category", "Count"]
            )
        else:
            frame = pd.DataFrame(raw or [])
            if len(frame.columns) < 2:
                return pd.DataFrame(columns=["Category", "Count"])
            frame = frame.iloc[:, :2].copy()
            frame.columns = ["Category", "Count"]

        frame["Count"] = pd.to_numeric(
            frame["Count"], errors="coerce"
        ).fillna(0)

        return frame[frame["Count"] > 0]

    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            st.subheader("Risk Intelligence")
            st.caption("Registered complaint risk profile")

            frame = distribution(stats.get("risk_distribution"))

            if frame.empty:
                st.info("No complaint risk data available.")
            else:
                total_risk = int(frame["Count"].sum())

                high_risk = frame.loc[
                    frame["Category"].isin(["High", "Critical"]),
                    "Count"
                ].sum()

                percentage = high_risk / total_risk * 100

                chart = alt.Chart(frame).mark_arc(
                    innerRadius=68,
                    outerRadius=96,
                    cornerRadius=4
                ).encode(
                    theta="Count:Q",
                    color=alt.Color(
                        "Category:N",
                        scale=alt.Scale(
                            domain=[
                                "Critical", "High", "Medium",
                                "Low", "Unknown"
                            ],
                            range=[
                                "#991B1B", "#EF4444", "#F59E0B",
                                "#0D9488", "#94A3B8"
                            ]
                        ),
                        legend=alt.Legend(
                            title=None, orient="bottom"
                        )
                    ),
                    tooltip=["Category", "Count"]
                )

                center = alt.Chart(pd.DataFrame({
                    "label": [f"{percentage:.0f}%"]
                })).mark_text(
                    fontSize=30,
                    fontWeight="bold",
                    color="#10243E"
                ).encode(text="label:N")

                st.altair_chart(
                    (chart + center).properties(height=230),
                    use_container_width=True
                )

                st.caption(
                    f"{int(high_risk)} of {total_risk} complaints "
                    "classified as High or Critical risk"
                )

    with right:
        with st.container(border=True):
            st.subheader("Fraud Exposure")
            st.caption("Registered complaint categories")

            frame = distribution(stats.get("fraud_categories"))

            if frame.empty:
                st.info("No complaint categories available.")
            else:
                total_categories = frame["Count"].sum()

                st.html(f"""
                <div class="fs-stat-value">
                    {int(total_categories):02d}
                </div>
                <div class="fs-stat-note">
                    Registered complaints
                </div>
                """)

                st.write("")

                for _, row in frame.sort_values(
                    "Count", ascending=False
                ).iterrows():
                    category = escape(str(row["Category"]))
                    count = int(row["Count"])
                    share = count / total_categories * 100

                    st.html(f"""
                    <div style="display:flex;
                                justify-content:space-between;
                                font-size:13px;color:#334155">
                        <span>{category}</span>
                        <strong>{count} · {share:.0f}%</strong>
                    </div>
                    <div class="fs-category-track">
                        <div style="width:{share:.2f}%;
                                    height:100%;
                                    background:linear-gradient(
                                        90deg,#173B63,#60A5FA
                                    );border-radius:8px">
                        </div>
                    </div>
                    """)

    with st.container(border=True):
        st.subheader("Case Management")
        st.caption("Search and review recorded investigations")

        search_col, risk_col, status_col = st.columns([2, 1, 1])

        search = search_col.text_input(
            "Search cases",
            placeholder="Call ID or fraud category"
        )

        risks = sorted({
            str(row["risk_level"])
            for row in records if row.get("risk_level")
        })

        statuses = sorted({
            str(row["investigation_status"])
            for row in records if row.get("investigation_status")
        })

        risk_filter = risk_col.selectbox(
            "Risk Level", ["All"] + risks
        )

        status_filter = status_col.selectbox(
            "Status", ["All"] + statuses
        )

        filtered = [
            row for row in records
            if (
                not search
                or search.lower() in str(
                    row.get("call_id", "")
                ).lower()
                or search.lower() in str(
                    row.get("fraud_category", "")
                ).lower()
            )
            and (
                risk_filter == "All"
                or row.get("risk_level") == risk_filter
            )
            and (
                status_filter == "All"
                or row.get("investigation_status") == status_filter
            )
        ]

        if filtered:
            table = pd.DataFrame(filtered)

            columns = {
                "fraud_category": "Fraud Category",
                "transaction_amount": "Amount",
                "risk_level": "Risk",
                "investigation_status": "Status",
                "created_at": "Recorded At",
                "call_id": "Call ID"
            }

            table = table[
                [key for key in columns if key in table]
            ].rename(columns=columns)

            if "Amount" in table:
                table["Amount"] = pd.to_numeric(
                    table["Amount"], errors="coerce"
                )

            def risk_style(value):
                colors = {
                    "Critical": ("#991B1B", "#FEE2E2"),
                    "High": ("#B91C1C", "#FEF2F2"),
                    "Medium": ("#B45309", "#FFF7ED"),
                    "Low": ("#047857", "#ECFDF5")
                }
                color, bg = colors.get(
                    value, ("#64748B", "#F1F5F9")
                )
                return (
                    f"color:{color};background-color:{bg};"
                    "font-weight:600"
                )

            styled = table.style

            if "Risk" in table:
                styled = styled.map(
                    risk_style, subset=["Risk"]
                )

            st.dataframe(
                styled,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Amount": st.column_config.NumberColumn(
                        format="₹%.2f"
                    )
                }
            )

            st.caption(
                f"Showing {len(filtered)} of "
                f"{len(records)} loaded investigations"
            )

        elif investigation_data is None:
            st.warning("Investigation data unavailable.")
        else:
            st.info("No matching investigations found.")


def show_distribution(data):
    if not data:
        st.info("No distribution data available.")
        return

    if isinstance(data, dict):
        frame = pd.DataFrame(
            list(data.items()),
            columns=["Category", "Count"]
        )
        st.bar_chart(frame.set_index("Category"))
        return

    frame = pd.DataFrame(data)

    if len(frame.columns) >= 2:
        st.bar_chart(
            frame.set_index(frame.columns[0])
        )
    else:
        st.dataframe(frame, hide_index=True)



def voice_calls():
    from html import escape

    def duration(value):
        if value is None:
            return "Unavailable"
        try:
            seconds = max(0, int(value))
            minutes, seconds = divmod(seconds, 60)
            return f"{minutes}m {seconds:02d}s"
        except (ValueError, TypeError):
            return "Unavailable"

    def status(row):
        return str(
            row.get("investigation_status") or "Not queued"
        ).strip().title()

    def metric(label, value, description):
        st.html(f"""
        <div style="
            background:#FFFFFF;
            border:1px solid #E2E8F0;
            border-radius:12px;
            padding:20px;
            min-height:132px;
            box-shadow:0 3px 12px #102D5008;">
            <div style="color:#64748B;font-size:13px;font-weight:600;">
                {escape(str(label))}
            </div>
            <div style="color:#102D50;font-size:30px;
                        font-weight:700;margin:10px 0;">
                {escape(str(value))}
            </div>
            <div style="color:#64748B;font-size:12px;">
                {escape(str(description))}
            </div>
        </div>
        """)

    st.html("""
    <div style="margin-bottom:24px;">
        <div style="color:#64748B;font-size:11px;
                    font-weight:700;letter-spacing:1.6px;">
            WORKSPACE / VOICE INTELLIGENCE
        </div>
        <h1 style="color:#102D50;font-size:32px;
                   margin:8px 0;letter-spacing:-0.8px;">
            Voice Calls
        </h1>
        <div style="color:#64748B;font-size:14px;">
            Review voice interactions, conversation records
            and investigation progress.
        </div>
    </div>
    """)

    with st.spinner("Loading voice calls..."):
        data = api_request("/api/calls")

    if data is None:
        if st.session_state.get("_last_api_status") == 404:
            st.warning("Voice call records are currently unavailable.")
        return

    records = data.get("calls", [])

    completed = sum(
        status(row) == "Completed" for row in records
    )

    successful = sum(
        row.get("call_successful") in (True, 1)
        for row in records
    )

    durations = []

    for row in records:
        try:
            value = row.get("duration_seconds")
            if value is not None and int(value) >= 0:
                durations.append(int(value))
        except (ValueError, TypeError):
            pass

    average = (
        duration(sum(durations) / len(durations))
        if durations else "N/A"
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric("Loaded Calls", len(records),
               "Available call records")

    with c2:
        metric("Successful Calls", successful,
               "Reported call success")

    with c3:
        metric("Investigated", completed,
               "Completed investigations")

    with c4:
        metric("Average Duration", average,
               "Calls with recorded duration")

    st.caption("Metrics reflect the currently loaded call records.")

    st.html("""
    <div style="
        background:linear-gradient(110deg,#081B33,#173F69);
        padding:24px;border-radius:12px;
        margin:18px 0;color:white;">
        <div style="font-size:11px;color:#93C5FD;
                    letter-spacing:1.4px;font-weight:600;">
            CONVERSATION OPERATIONS
        </div>
        <div style="font-size:22px;font-weight:650;margin:8px 0;">
            Voice Interaction Registry
        </div>
        <div style="font-size:13px;color:#B9CBE0;">
            Review call history and access conversation intelligence
            from a centralized workspace.
        </div>
    </div>
    """)

    if not records:
        st.info("No voice calls available.")
        return

    st.subheader("Call Registry")

    languages = sorted({
        str(row.get("preferred_language") or "Unknown")
        for row in records
    })

    statuses = sorted({
        status(row) for row in records
    })

    f1, f2, f3 = st.columns([2, 1, 1])

    with f1:
        search = st.text_input(
            "Search calls",
            placeholder="Search by call ID...",
            key="vc_search"
        ).strip().lower()

    with f2:
        language = st.selectbox(
            "Language",
            ["All languages"] + languages,
            key="vc_language"
        )

    with f3:
        investigation = st.selectbox(
            "Investigation status",
            ["All statuses"] + statuses,
            key="vc_status"
        )

    filtered = [
        row for row in records
        if (
            not search
            or search in str(row.get("call_id", "")).lower()
        )
        and (
            language == "All languages"
            or str(row.get("preferred_language") or "Unknown")
            == language
        )
        and (
            investigation == "All statuses"
            or status(row) == investigation
        )
    ]

    st.caption(
        f"Showing {len(filtered)} of {len(records)} loaded calls"
    )

    if not filtered:
        st.info("No calls match the selected filters.")
        return

    frame = pd.DataFrame([
        {
            "Call ID": row.get("call_id"),
            "Language": row.get("preferred_language") or "Unknown",
            "Sentiment": row.get("user_sentiment") or "Unknown",
            "Duration": duration(row.get("duration_seconds")),
            "Outcome": (
                "Successful"
                if row.get("call_successful") in (True, 1)
                else "Unsuccessful"
                if row.get("call_successful") in (False, 0)
                else "Unknown"
            ),
            "Investigation": status(row),
            "Created At": row.get("created_at")
        }
        for row in filtered
    ])

    def status_style(value):
        colors = {
            "Completed": ("#DCFCE7", "#166534"),
            "Successful": ("#DCFCE7", "#166534"),
            "Processing": ("#DBEAFE", "#1D4ED8"),
            "Pending": ("#FEF3C7", "#92400E"),
            "Failed": ("#FEE2E2", "#991B1B"),
            "Unsuccessful": ("#FEE2E2", "#991B1B")
        }

        background, color = colors.get(
            value, ("#F1F5F9", "#475569")
        )

        return (
            f"background-color:{background};"
            f"color:{color};font-weight:600;"
        )

    styled = frame.style.map(
        status_style,
        subset=["Outcome", "Investigation"]
    )

    st.dataframe(
        styled,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Call ID": st.column_config.TextColumn(
                "Call ID", width="medium"
            ),
            "Investigation": st.column_config.TextColumn(
                "Investigation", width="medium"
            )
        }
    )

    st.divider()
    st.subheader("Conversation Viewer")

    call_id = select_call(filtered, "vc_selected_call")

    if not call_id:
        return

    with st.spinner("Loading conversation details..."):
        details = api_request(
            f"/api/calls/{quote(call_id, safe='')}"
        )

    if details is None:
        return

    st.html(f"""
    <div style="background:#F1F5F9;
                border:1px solid #E2E8F0;
                border-radius:10px;padding:16px;
                margin:10px 0 20px;">
        <div style="color:#64748B;font-size:11px;
                    font-weight:700;letter-spacing:1px;">
            SELECTED CONVERSATION
        </div>
        <div style="color:#102D50;font-size:14px;
                    font-weight:600;margin-top:7px;
                    overflow-wrap:anywhere;">
            {escape(str(call_id))}
        </div>
    </div>
    """)

    d1, d2, d3, d4 = st.columns(4)

    with d1:
        metric("Language",
               details.get("preferred_language") or "Unknown",
               "Conversation language")

    with d2:
        metric("Sentiment",
               details.get("user_sentiment") or "Unknown",
               "Reported customer sentiment")

    with d3:
        metric("Duration",
               duration(details.get("duration_seconds")),
               "Conversation length")

    with d4:
        metric("Investigation", status(details),
               "Processing status")

    summary_tab, transcript_tab = st.tabs([
        "Call Summary",
        "Conversation Transcript"
    ])

    with summary_tab:
        with st.container(border=True):
            st.subheader("Conversation Summary")
            st.text(
                details.get("call_summary")
                or "Summary unavailable."
            )

    with transcript_tab:
        transcript = (
            details.get("sanitized_transcript")
            or "Transcript unavailable."
        )

        st.caption("Sanitized conversation record")

        with st.container(border=True):
            st.text(transcript)



def investigations():
    from html import escape
    from decimal import Decimal, InvalidOperation

    def risk(row):
        return str(
            row.get("risk_level") or "Unknown"
        ).strip().title()

    def amount(value):
        if value is None:
            return "Unknown"
        try:
            number = Decimal(str(value))
            if not number.is_finite():
                return "Unknown"
            return f"₹{number:,.2f}"
        except (InvalidOperation, ValueError, TypeError):
            return "Unknown"

    def metric(label, value, description, color="#102D50"):
        st.html(f"""
        <div style="
            background:#FFFFFF;
            border:1px solid #E2E8F0;
            border-radius:12px;
            padding:20px;
            min-height:132px;
            box-shadow:0 3px 12px #102D5008;">
            <div style="color:#64748B;font-size:13px;font-weight:600;">
                {escape(str(label))}
            </div>
            <div style="color:{color};font-size:26px;
                        font-weight:700;margin:10px 0;
                        overflow-wrap:anywhere;">
                {escape(str(value))}
            </div>
            <div style="color:#64748B;font-size:12px;">
                {escape(str(description))}
            </div>
        </div>
        """)

    def report_section(title, value):
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.text(str(value or "Information unavailable."))

    st.html("""
    <div style="margin-bottom:24px;">
        <div style="color:#64748B;font-size:11px;
                    font-weight:700;letter-spacing:1.6px;">
            WORKSPACE / FRAUD INTELLIGENCE
        </div>
        <h1 style="color:#102D50;font-size:32px;
                   margin:8px 0;letter-spacing:-0.8px;">
            Fraud Investigations
        </h1>
        <div style="color:#64748B;font-size:14px;">
            Review AI-assisted fraud analysis, risk assessments
            and recommended safety actions.
        </div>
    </div>
    """)

    with st.spinner("Loading investigations..."):
        data = api_request("/api/investigations")

    if data is None:
        if st.session_state.get("_last_api_status") == 404:
            st.warning("Investigation records are currently unavailable.")
        return

    records = data.get("investigations", [])

    high_risk = sum(
        risk(row) == "High" for row in records
    )

    critical = sum(
        risk(row) == "Critical" for row in records
    )

    total_amount = Decimal("0")
    known_amounts = 0

    for row in records:
        try:
            value = row.get("transaction_amount")
            if value is not None:
                number = Decimal(str(value))
                if number.is_finite() and number >= 0:
                    total_amount += number
                    known_amounts += 1
        except (InvalidOperation, ValueError, TypeError):
            pass

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric("Investigations", len(records),
               "Loaded investigation records")

    with c2:
        metric("High Risk", high_risk,
               "High-risk incidents", "#C2410C")

    with c3:
        metric("Critical Risk", critical,
               "Critical-risk incidents", "#B91C1C")

    with c4:
        metric(
            "Reported Exposure",
            amount(total_amount) if known_amounts else "N/A",
            "Sum of known reported amounts"
        )

    st.caption(
        "Metrics reflect loaded investigations. "
        "Reported exposure is not a confirmed financial loss."
    )

    st.html("""
    <div style="
        background:linear-gradient(110deg,#081B33,#173F69);
        padding:24px;border-radius:12px;
        margin:18px 0;color:white;">
        <div style="font-size:11px;color:#93C5FD;
                    letter-spacing:1.4px;font-weight:600;">
            AI INVESTIGATION WORKSPACE
        </div>
        <div style="font-size:22px;font-weight:650;margin:8px 0;">
            Fraud Intelligence Center
        </div>
        <div style="font-size:13px;color:#B9CBE0;">
            Review structured incident findings, fraud classifications
            and risk-based safety recommendations.
        </div>
    </div>
    """)

    if not records:
        st.info("No investigations available.")
        return

    st.subheader("Investigation Registry")

    categories = sorted({
        str(row.get("fraud_category") or "Unknown")
        for row in records
    })

    risk_levels = sorted({
        risk(row) for row in records
    })

    f1, f2, f3 = st.columns([2, 1, 1])

    with f1:
        search = st.text_input(
            "Search investigations",
            placeholder="Search by call ID or fraud category...",
            key="inv_search"
        ).strip().lower()

    with f2:
        category = st.selectbox(
            "Fraud category",
            ["All categories"] + categories,
            key="inv_category"
        )

    with f3:
        selected_risk = st.selectbox(
            "Risk level",
            ["All risks"] + risk_levels,
            key="inv_risk"
        )

    filtered = [
        row for row in records
        if (
            not search
            or search in str(row.get("call_id", "")).lower()
            or search in str(row.get("fraud_category", "")).lower()
        )
        and (
            category == "All categories"
            or str(row.get("fraud_category") or "Unknown")
            == category
        )
        and (
            selected_risk == "All risks"
            or risk(row) == selected_risk
        )
    ]

    st.caption(
        f"Showing {len(filtered)} of {len(records)} investigations"
    )

    if not filtered:
        st.info("No investigations match the selected filters.")
        return

    frame = pd.DataFrame([
        {
            "Call ID": row.get("call_id"),
            "Fraud Category": row.get("fraud_category") or "Unknown",
            "Amount": amount(row.get("transaction_amount")),
            "Risk Level": risk(row),
            "Complaint Reference": (
                row.get("complaint_reference_id")
                or row.get("reference_id")
                or "Unavailable"
            ),
            "Created At": row.get("created_at")
        }
        for row in filtered
    ])

    def risk_style(value):
        colors = {
            "Critical": ("#FEE2E2", "#991B1B"),
            "High": ("#FFEDD5", "#C2410C"),
            "Medium": ("#FEF3C7", "#92400E"),
            "Low": ("#DCFCE7", "#166534")
        }

        background, color = colors.get(
            value, ("#F1F5F9", "#475569")
        )

        return (
            f"background-color:{background};"
            f"color:{color};font-weight:600;"
        )

    st.dataframe(
        frame.style.map(risk_style, subset=["Risk Level"]),
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("Investigation Report")

    call_id = select_call(filtered, "inv_selected_call")

    if not call_id:
        return

    with st.spinner("Loading investigation report..."):
        details = api_request(
            f"/api/investigations/{quote(call_id, safe='')}"
        )

    if details is None:
        return

    st.html(f"""
    <div style="background:#F1F5F9;
                border:1px solid #E2E8F0;
                border-radius:10px;padding:16px;
                margin:10px 0 20px;">
        <div style="color:#64748B;font-size:11px;
                    font-weight:700;letter-spacing:1px;">
            SELECTED INVESTIGATION
        </div>
        <div style="color:#102D50;font-size:14px;
                    font-weight:600;margin-top:7px;
                    overflow-wrap:anywhere;">
            {escape(str(call_id))}
        </div>
    </div>
    """)

    st.caption(
        "AI-assisted findings | Simulated banking environment"
    )

    risk_colors = {
        "Critical": "#B91C1C",
        "High": "#C2410C",
        "Medium": "#A16207",
        "Low": "#15803D"
    }

    d1, d2, d3 = st.columns(3)

    with d1:
        metric(
            "Fraud Category",
            details.get("fraud_category") or "Unknown",
            "AI fraud classification"
        )

    with d2:
        metric(
            "Transaction Amount",
            amount(details.get("transaction_amount")),
            "Reported transaction value"
        )

    with d3:
        metric(
            "Risk Level",
            risk(details),
            "AI-assisted risk assessment",
            risk_colors.get(risk(details), "#102D50")
        )

    overview_tab, risk_tab, safety_tab, summary_tab = st.tabs([
        "Incident Overview",
        "Risk Assessment",
        "Safety Guidance",
        "AI Summary"
    ])

    with overview_tab:
        report_section(
            "Incident Description",
            details.get("incident_description")
        )

    with risk_tab:
        report_section(
            "Risk Assessment",
            details.get("risk_reason")
        )

        report_section(
            "Escalation Reason",
            details.get("escalation_reason")
        )

    with safety_tab:
        report_section(
            "Safety Recommendations",
            details.get("safety_guidance")
        )

    with summary_tab:
        report_section(
            "Investigation Summary",
            details.get("final_response")
        )



def fs_page_header(section, title, description):
    from html import escape

    st.html(f"""
    <div style="margin-bottom:24px;">
        <div style="color:#64748B;font-size:11px;
                    font-weight:700;letter-spacing:1.6px;">
            WORKSPACE / {escape(section.upper())}
        </div>
        <h1 style="color:#102D50;font-size:32px;
                   margin:8px 0;letter-spacing:-0.8px;">
            {escape(title)}
        </h1>
        <div style="color:#64748B;font-size:14px;">
            {escape(description)}
        </div>
    </div>
    """)


def fs_metric(label, value, description, color="#102D50"):
    from html import escape

    st.html(f"""
    <div style="
        background:#FFFFFF;
        border:1px solid #E2E8F0;
        border-radius:12px;
        padding:20px;
        min-height:132px;
        box-shadow:0 3px 12px #102D5008;">
        <div style="color:#64748B;font-size:13px;font-weight:600;">
            {escape(str(label))}
        </div>
        <div style="color:{color};font-size:28px;
                    font-weight:700;margin:10px 0;
                    overflow-wrap:anywhere;">
            {escape(str(value))}
        </div>
        <div style="color:#64748B;font-size:12px;">
            {escape(str(description))}
        </div>
    </div>
    """)


def fs_banner(label, title, description):
    from html import escape

    st.html(f"""
    <div style="
        background:linear-gradient(110deg,#081B33,#173F69);
        padding:24px;border-radius:12px;
        margin:18px 0;color:white;">
        <div style="font-size:11px;color:#93C5FD;
                    letter-spacing:1.4px;font-weight:600;">
            {escape(label)}
        </div>
        <div style="font-size:22px;font-weight:650;margin:8px 0;">
            {escape(title)}
        </div>
        <div style="font-size:13px;color:#B9CBE0;">
            {escape(description)}
        </div>
    </div>
    """)


def fs_status_style(value):
    colors = {
        "Critical": ("#FEE2E2", "#991B1B"),
        "High": ("#FFEDD5", "#C2410C"),
        "Medium": ("#FEF3C7", "#92400E"),
        "Low": ("#DCFCE7", "#166534"),
        "Registered": ("#DCFCE7", "#166534"),
        "Completed": ("#DCFCE7", "#166534"),
        "Pending": ("#FEF3C7", "#92400E"),
        "Processing": ("#DBEAFE", "#1D4ED8"),
        "Failed": ("#FEE2E2", "#991B1B")
    }

    background, color = colors.get(
        str(value), ("#F1F5F9", "#475569")
    )

    return (
        f"background-color:{background};"
        f"color:{color};font-weight:600;"
    )


def fs_amount(value):
    from decimal import Decimal, InvalidOperation

    try:
        number = Decimal(str(value))
        if not number.is_finite() or number < 0:
            return "Unknown"
        return f"₹{number:,.2f}"
    except (InvalidOperation, ValueError, TypeError):
        return "Unknown"


def fs_report(title, value):
    with st.container(border=True):
        st.markdown(f"**{title}**")

        if isinstance(value, list):
            for item in value:
                st.text(str(item))
        else:
            st.text(
                str(value)
                if value is not None and value != ""
                else "Information unavailable."
            )


def complaints():
    from decimal import Decimal, InvalidOperation

    fs_page_header(
        "Complaint Operations",
        "Complaints",
        "Review and manage simulated fraud complaint records."
    )

    notice = st.session_state.pop("fs_complaint_notice", None)

    if notice:
        st.success(notice)

    with st.spinner("Loading complaints..."):
        data = api_request("/api/complaints")

    if data is None:
        if st.session_state.get("_last_api_status") == 404:
            st.warning("Complaint records are currently unavailable.")
        return

    records = data.get("complaints", [])

    registered = sum(
        row.get("status") == "Registered"
        for row in records
    )

    high_risk = sum(
        row.get("risk_level") in ("High", "Critical")
        for row in records
    )

    total_amount = Decimal("0")
    known_amounts = 0

    for row in records:
        try:
            value = Decimal(str(row.get("transaction_amount")))
            if value.is_finite() and value >= 0:
                total_amount += value
                known_amounts += 1
        except (InvalidOperation, ValueError, TypeError):
            pass

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        fs_metric("Complaints", len(records),
                  "Loaded complaint records")

    with c2:
        fs_metric("Registered", registered,
                  "Simulated registrations", "#15803D")

    with c3:
        fs_metric("High / Critical", high_risk,
                  "Priority risk cases", "#C2410C")

    with c4:
        fs_metric(
            "Reported Exposure",
            fs_amount(total_amount) if known_amounts else "N/A",
            "Reported transaction amounts"
        )

    st.caption(
        "Metrics reflect loaded records. "
        "Reported exposure is not confirmed financial loss."
    )

    fs_banner(
        "COMPLAINT OPERATIONS",
        "Complaint Management Center",
        "Review registered cases and simulated complaint references."
    )

    registry_tab, register_tab = st.tabs([
        "Complaint Registry",
        "Register Complaint"
    ])

    with registry_tab:

        if not records:
            st.info("No complaints available.")

        else:
            f1, f2, f3 = st.columns([2, 1, 1])

            with f1:
                search = st.text_input(
                    "Search complaints",
                    placeholder="Reference ID or call ID...",
                    key="cmp_search"
                ).strip().lower()

            with f2:
                risk_filter = st.selectbox(
                    "Risk level",
                    ["All"] + sorted({
                        str(r.get("risk_level") or "Unknown")
                        for r in records
                    }),
                    key="cmp_risk"
                )

            with f3:
                status_filter = st.selectbox(
                    "Status",
                    ["All"] + sorted({
                        str(r.get("status") or "Unknown")
                        for r in records
                    }),
                    key="cmp_status"
                )

            filtered = [
                row for row in records
                if (
                    not search
                    or search in str(
                        row.get("complaint_reference_id", "")
                    ).lower()
                    or search in str(
                        row.get("call_id", "")
                    ).lower()
                )
                and (
                    risk_filter == "All"
                    or str(row.get("risk_level") or "Unknown")
                    == risk_filter
                )
                and (
                    status_filter == "All"
                    or str(row.get("status") or "Unknown")
                    == status_filter
                )
            ]

            st.caption(
                f"Showing {len(filtered)} of {len(records)} complaints"
            )

            if not filtered:
                st.info("No complaints match the selected filters.")

            else:
                frame = pd.DataFrame([
                    {
                        "Reference ID": row.get("complaint_reference_id"),
                        "Fraud Category": row.get("fraud_category"),
                        "Amount": fs_amount(row.get("transaction_amount")),
                        "Risk Level": row.get("risk_level"),
                        "Status": row.get("status"),
                        "Registered At": row.get("created_at")
                    }
                    for row in filtered
                ])

                st.dataframe(
                    frame.style.map(
                        fs_status_style,
                        subset=["Risk Level", "Status"]
                    ),
                    use_container_width=True,
                    hide_index=True
                )

                references = [
                    row["complaint_reference_id"]
                    for row in filtered
                    if row.get("complaint_reference_id")
                ]

                if references:
                    reference = st.selectbox(
                        "Complaint Reference",
                        references,
                        key="cmp_reference"
                    )

                    with st.spinner("Loading complaint details..."):
                        details = api_request(
                            f"/api/complaints/{quote(reference, safe='')}"
                        )

                    if details:
                        st.divider()
                        st.subheader("Complaint Details")
                        st.code(reference, language=None)

                        d1, d2, d3 = st.columns(3)

                        with d1:
                            fs_metric(
                                "Fraud Category",
                                details.get("fraud_category") or "Unknown",
                                "Incident classification"
                            )

                        with d2:
                            fs_metric(
                                "Risk Level",
                                details.get("risk_level") or "Unknown",
                                "Assigned risk assessment"
                            )

                        with d3:
                            fs_metric(
                                "Status",
                                details.get("status") or "Unknown",
                                "Complaint registration status"
                            )

                        fs_report(
                            "Incident Description",
                            details.get("incident_description")
                        )

                        fs_report(
                            "Registration Date",
                            details.get("created_at")
                        )

    with register_tab:
        st.subheader("Register Simulated Complaint")

        st.info(
            "This creates a simulated complaint only. "
            "No complaint is submitted to a real bank."
        )

        with st.spinner("Loading eligible investigations..."):
            investigation_data = api_request("/api/investigations")

        if investigation_data:
            registered_calls = {
                row.get("call_id") for row in records
                if row.get("call_id")
            }

            eligible = [
                row for row in investigation_data.get(
                    "investigations", []
                )
                if row.get("call_id")
                and row.get("call_id") not in registered_calls
                and not row.get("complaint_reference_id")
                and not row.get("reference_id")
            ]

            call_id = select_call(
                eligible, "cmp_registration_call"
            )

            if not call_id:
                st.info("No unregistered investigations in loaded records.")

            else:
                previous_call = st.session_state.get(
                    "cmp_confirmation_call"
                )

                if previous_call != call_id:
                    st.session_state.pop("cmp_confirm", None)
                    st.session_state["cmp_confirmation_call"] = call_id

                confirmed = st.checkbox(
                    "Customer has explicitly confirmed "
                    "simulated complaint registration.",
                    key="cmp_confirm"
                )

                if st.button(
                    "Register Complaint",
                    disabled=not confirmed,
                    type="primary",
                    key="cmp_register_button"
                ):
                    result = api_request(
                        "/api/complaints/register",
                        method="POST",
                        payload={
                            "call_id": call_id,
                            "customer_confirmed": confirmed,
                            "is_simulated": True
                        }
                    )

                    if result:
                        st.session_state["fs_complaint_notice"] = (
                            "Simulated complaint reference: "
                            + str(result.get("complaint_reference_id", ""))
                        )

                        st.session_state.pop(
                            "cmp_confirmation_call", None
                        )

                        st.rerun()


def escalations():

    fs_page_header(
        "Human Review",
        "Human Escalations",
        "Monitor fraud incidents requiring human intervention."
    )

    with st.spinner("Loading escalations..."):
        data = api_request("/api/escalations")

    if data is None:
        if st.session_state.get("_last_api_status") == 404:
            st.warning("Escalation records are currently unavailable.")
        return

    records = data.get("escalations", [])

    pending = sum(
        row.get("status") == "Pending"
        for row in records
    )

    priority = sum(
        row.get("risk_level") in ("High", "Critical")
        and row.get("status") == "Pending"
        for row in records
    )

    callbacks = sum(
        row.get("callback_requested") in (True, 1)
        for row in records
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        fs_metric("Escalations", len(records),
                  "Loaded review requests")

    with c2:
        fs_metric("Pending Review", pending,
                  "Awaiting human review", "#A16207")

    with c3:
        fs_metric("Priority Cases", priority,
                  "Pending high or critical risk", "#B91C1C")

    with c4:
        fs_metric("Callbacks", callbacks,
                  "Callback requests")

    st.caption("Metrics reflect the currently loaded escalation records.")

    fs_banner(
        "HUMAN REVIEW OPERATIONS",
        "Escalation Command Center",
        "Monitor priority cases and requests requiring manual review."
    )

    if not records:
        st.info("No escalation requests available.")
        return

    st.subheader("Review Queue")

    f1, f2, f3 = st.columns([2, 1, 1])

    with f1:
        search = st.text_input(
            "Search escalations",
            placeholder="Search by call ID or reason...",
            key="esc_search"
        ).strip().lower()

    with f2:
        status_filter = st.selectbox(
            "Status",
            ["All"] + sorted({
                str(r.get("status") or "Unknown")
                for r in records
            }),
            key="esc_status"
        )

    with f3:
        risk_filter = st.selectbox(
            "Risk level",
            ["All"] + sorted({
                str(r.get("risk_level") or "Unknown")
                for r in records
            }),
            key="esc_risk"
        )

    filtered = [
        row for row in records
        if (
            not search
            or search in str(row.get("call_id", "")).lower()
            or search in str(
                row.get("escalation_reason", "")
            ).lower()
        )
        and (
            status_filter == "All"
            or str(row.get("status") or "Unknown") == status_filter
        )
        and (
            risk_filter == "All"
            or str(row.get("risk_level") or "Unknown") == risk_filter
        )
    ]

    priority_order = {
        "Critical": 0,
        "High": 1,
        "Medium": 2,
        "Low": 3
    }

    filtered.sort(
        key=lambda row: (
            row.get("status") != "Pending",
            priority_order.get(row.get("risk_level"), 4)
        )
    )

    st.caption(
        f"Showing {len(filtered)} of {len(records)} escalation requests"
    )

    if not filtered:
        st.info("No escalations match the selected filters.")
        return

    frame = pd.DataFrame([
        {
            "Call ID": row.get("call_id"),
            "Escalation Reason": row.get("escalation_reason"),
            "Risk Level": row.get("risk_level"),
            "Callback": (
                "Requested"
                if row.get("callback_requested") in (True, 1)
                else "Not requested"
                if row.get("callback_requested") in (False, 0)
                else "Unknown"
            ),
            "Status": row.get("status"),
            "Created At": row.get("created_at")
        }
        for row in filtered
    ])

    st.dataframe(
        frame.style.map(
            fs_status_style,
            subset=["Risk Level", "Status"]
        ),
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("Escalation Details")

    call_id = select_call(filtered, "esc_selected_call")

    if call_id:
        selected = next(
            row for row in filtered
            if row.get("call_id") == call_id
        )

        st.code(call_id, language=None)

        fs_report(
            "Escalation Reason",
            selected.get("escalation_reason")
        )

        fs_report(
            "Review Status",
            selected.get("status")
        )

    st.caption(
        "Escalation records represent review requests, "
        "not completed live transfers or actual callbacks."
    )


def analytics():
    import math
    from html import escape

    fs_page_header(
        "Conversation Intelligence",
        "Conversation Analytics",
        "Evaluate AI conversation quality, safety and reliability."
    )

    with st.spinner("Loading conversations..."):
        data = api_request("/api/calls")

    if data is None:
        if st.session_state.get("_last_api_status") == 404:
            st.warning("Conversation records are currently unavailable.")
        return

    records = data.get("calls", [])

    if not records:
        st.info("No conversations available for evaluation.")
        return

    fs_banner(
        "QUALITY ASSURANCE",
        "Conversation Intelligence Center",
        "Review AI-assisted performance across five evaluation dimensions."
    )

    left, right = st.columns([3, 1])

    with left:
        call_id = select_call(
            records, "evaluation_call"
        )

    if not call_id:
        return

    endpoint = (
        f"/api/evaluations/{quote(call_id, safe='')}"
    )

    selected = next(
        row for row in records
        if row.get("call_id") == call_id
    )

    can_evaluate = (
        selected.get("investigation_status") == "Completed"
    )

    with right:
        st.write("")
        st.write("")

        evaluate = st.button(
            "Evaluate Conversation",
            type="primary",
            disabled=not can_evaluate,
            use_container_width=True
        )

    if not can_evaluate:
        st.caption(
            "Evaluation requires a completed investigation."
        )

    if evaluate:
        with st.spinner("Evaluating conversation..."):
            result = api_request(endpoint, method="POST")

        if result:
            st.success("Evaluation completed.")

    with st.spinner("Loading evaluation..."):
        result = api_request(endpoint)

    if result is None:
        st.info("No evaluation available for this call.")
        return

    evaluation = result.get("evaluation", result)

    def valid_score(value):
        try:
            number = float(value)
            if math.isfinite(number) and 0 <= number <= 100:
                return number
        except (TypeError, ValueError):
            pass
        return None

    overall = valid_score(evaluation.get("overall_score"))

    metrics = {
        "context_retention_score": "Context Retention",
        "fraud_identification_score": "Fraud Identification",
        "safety_guidance_score": "Safety Guidance",
        "response_relevance_score": "Response Relevance",
        "privacy_compliance_score": "Privacy Compliance"
    }

    scores = {
        label: valid_score(evaluation.get(key))
        for key, label in metrics.items()
    }

    available = {
        label: score for label, score in scores.items()
        if score is not None
    }

    best = max(available, key=available.get) if available else "N/A"
    lowest = min(available, key=available.get) if available else "N/A"

    flag = evaluation.get("hallucination_detected")

    flag_label = (
        "Flagged" if flag in (True, 1)
        else "Not flagged" if flag in (False, 0)
        else "Unknown"
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        fs_metric(
            "Overall Quality",
            f"{overall:.1f}/100" if overall is not None else "N/A",
            "AI-generated weighted score"
        )

    with c2:
        fs_metric(
            "Highest Dimension",
            f"{available[best]:.1f}/100" if available else "N/A",
            best, "#15803D"
        )

    with c3:
        fs_metric(
            "Lowest Dimension",
            f"{available[lowest]:.1f}/100" if available else "N/A",
            lowest, "#A16207"
        )

    with c4:
        fs_metric(
            "Hallucination Check",
            flag_label,
            "AI evaluator assessment",
            "#B91C1C" if flag_label == "Flagged" else "#102D50"
        )

    st.caption(
        "Scores are AI-generated assessments, "
        "not independently verified compliance measurements."
    )

    st.divider()

    score_tab, feedback_tab = st.tabs([
        "Performance Breakdown",
        "Evaluation Feedback"
    ])

    with score_tab:

        st.subheader("Evaluation Dimensions")

        for label, score in scores.items():

            if score is None:
                st.caption(f"{label}: unavailable")
                continue

            color = (
                "#059669" if score >= 90
                else "#2563EB" if score >= 75
                else "#D97706" if score >= 50
                else "#DC2626"
            )

            st.html(f"""
            <div style="
                background:white;
                border:1px solid #E2E8F0;
                border-radius:10px;padding:18px;
                margin-bottom:12px;">
                <div style="display:flex;
                            justify-content:space-between;
                            margin-bottom:12px;">
                    <span style="color:#102D50;font-weight:600;">
                        {escape(label)}
                    </span>
                    <span style="color:{color};font-weight:700;">
                        {score:.1f}/100
                    </span>
                </div>
                <div style="background:#E2E8F0;height:9px;
                            border-radius:8px;overflow:hidden;">
                    <div style="background:{color};
                                width:{score}%;height:9px;
                                border-radius:8px;">
                    </div>
                </div>
            </div>
            """)

        if flag_label == "Flagged":
            st.warning("Potential unsupported claims detected.")
        elif flag_label == "Not flagged":
            st.info("The evaluator reported no hallucinations.")
        else:
            st.info("Hallucination assessment unavailable.")

    with feedback_tab:

        notes = evaluation.get("evaluation_notes", {})

        if isinstance(notes, dict):

            fs_report(
                "Conversation Strengths",
                notes.get("strengths")
            )

            fs_report(
                "Improvement Areas",
                notes.get("improvement_areas")
            )

            fs_report(
                "Evaluation Notes",
                notes.get("evaluation_notes")
            )

        elif notes:
            fs_report("Evaluation Notes", notes)

        else:
            st.info("No evaluation feedback available.")


def user_management():
    if st.session_state.user.get("role") != "Admin":
        st.error("Administrator access required.")
        return

    st.html("""
    <div class="fs-heading">
        <div>
            <div class="fs-breadcrumb">
                ADMINISTRATION / USER MANAGEMENT
            </div>
            <h1>User Management</h1>
            <div style="color:#64748B;font-size:13px">
                Manage accounts and access permissions
            </div>
        </div>
    </div>
    """)

    with st.spinner("Loading users..."):
        result = api_request("/api/users")

    if result is None:
        if st.session_state.get("_last_api_status") == 404:
            st.warning("User records are currently unavailable.")
        return

    users = result.get("users", [])

    metrics = [
        ("Total Users", "total_users", "#2563EB"),
        ("Active Users", "active_users", "#059669"),
        ("Inactive Users", "inactive_users", "#DC2626")
    ]

    for col, (label, key, color) in zip(st.columns(3), metrics):
        count = int(result.get(key, 0))

        col.html(f"""
        <div style="background:white;padding:22px;
                    border:1px solid #E2E8F0;
                    border-radius:14px;
                    border-top:3px solid {color};
                    box-shadow:0 4px 15px #10243E08">
            <div style="font-size:13px;color:#64748B">
                {label}
            </div>
            <div style="font-size:38px;font-weight:800;
                        color:#10243E;margin-top:10px">
                {count:02d}
            </div>
        </div>
        """)

    st.write("")

    if st.session_state.get("user_notice"):
        st.success(st.session_state.pop("user_notice"))

    accounts_tab, create_tab, access_tab = st.tabs([
        "Registered Users",
        "Create Account",
        "Manage Access"
    ])

    with accounts_tab:
        with st.container(border=True):
            st.subheader("Registered Users")
            st.caption("Directory of authorized personnel")

            search_col, role_col, status_col = st.columns([2, 1, 1])

            search = search_col.text_input(
                "Search users",
                placeholder="Name or email"
            )

            role_filter = role_col.selectbox(
                "Role", ["All", "Admin", "Analyst"]
            )

            status_filter = status_col.selectbox(
                "Status", ["All", "Active", "Inactive"]
            )

            rows = []

            for user in users:
                status = (
                    "Active" if user["is_active"]
                    else "Inactive"
                )

                searchable = (
                    user["full_name"] + " " + user["email"]
                ).lower()

                if search.lower() not in searchable:
                    continue

                if role_filter != "All" and user["role"] != role_filter:
                    continue

                if status_filter != "All" and status != status_filter:
                    continue

                rows.append({
                    "Name": user["full_name"],
                    "Email": user["email"],
                    "Role": user["role"],
                    "Status": status,
                    "Created At": user.get("created_at")
                })

            if rows:
                frame = pd.DataFrame(rows)

                def status_style(value):
                    if value == "Active":
                        return (
                            "color:#047857;"
                            "background-color:#ECFDF5;"
                            "font-weight:600"
                        )
                    return (
                        "color:#B91C1C;"
                        "background-color:#FEF2F2;"
                        "font-weight:600"
                    )

                st.dataframe(
                    frame.style.map(
                        status_style,
                        subset=["Status"]
                    ),
                    hide_index=True,
                    use_container_width=True
                )

                st.caption(
                    f"Showing {len(rows)} of {len(users)} users"
                )
            else:
                st.info("No matching users found.")

    with create_tab:
        with st.container(border=True):
            st.subheader("Create New Account")
            st.caption(
                "Provision an account for authorized personnel."
            )

            with st.form("create_user_form", clear_on_submit=True):
                left, right = st.columns(2)

                full_name = left.text_input("Full Name")
                email = right.text_input("Email Address")

                password = left.text_input(
                    "Password",
                    type="password",
                    help="Minimum 12 characters"
                )

                confirm = right.text_input(
                    "Confirm Password",
                    type="password"
                )

                role = st.selectbox(
                    "Account Role",
                    ["Analyst", "Admin"]
                )

                approved = st.checkbox(
                    "I authorize this account and its assigned role."
                )

                submitted = st.form_submit_button(
                    "Create Account",
                    type="primary",
                    use_container_width=True
                )

            if submitted:
                if len(full_name.strip()) < 2 or not email.strip():
                    st.error("Enter a valid name and email.")

                elif not 12 <= len(password) <= 128:
                    st.error("Password must contain 12-128 characters.")

                elif password != confirm:
                    st.error("Passwords do not match.")

                elif not approved:
                    st.warning("Confirm account authorization.")

                else:
                    created = api_request(
                        "/api/users",
                        method="POST",
                        payload={
                            "full_name": full_name.strip(),
                            "email": email.strip(),
                            "password": password,
                            "role": role
                        }
                    )

                    if created:
                        st.session_state.user_notice = (
                            "Account created successfully."
                        )
                        st.rerun()

    with access_tab:
        with st.container(border=True):
            st.subheader("Account Access")
            st.caption(
                "Activate, deactivate or reset Analyst accounts."
            )

            analysts = {
                user["id"]: user
                for user in users
                if user["role"] == "Analyst"
            }

            if not analysts:
                st.info("No Analyst accounts available.")
            else:
                selected_id = st.selectbox(
                    "Select Account",
                    list(analysts),
                    format_func=lambda uid: (
                        analysts[uid]["full_name"] + " — "
                        + analysts[uid]["email"]
                    )
                )

                selected_user = analysts[selected_id]
                active = bool(selected_user["is_active"])

                left, right = st.columns(2)

                left.metric(
                    "Account Status",
                    "Active" if active else "Inactive"
                )

                right.metric("Role", selected_user["role"])

                action = "Deactivate" if active else "Activate"

                confirmed = st.checkbox(
                    f"Confirm {action.lower()} account",
                    key=f"status_confirm_{selected_id}_{active}"
                )

                if st.button(
                    f"{action} Account",
                    disabled=not confirmed,
                    use_container_width=True
                ):
                    updated = api_request(
                        f"/api/users/{selected_id}/status",
                        method="PATCH",
                        payload={"is_active": not active}
                    )

                    if updated:
                        st.session_state.user_notice = (
                            "Account status updated successfully."
                        )
                        st.rerun()

                st.divider()
                st.subheader("Reset Password")

                with st.form(
                    f"reset_password_{selected_id}",
                    clear_on_submit=True
                ):
                    new_password = st.text_input(
                        "New Password",
                        type="password"
                    )

                    confirm_password = st.text_input(
                        "Confirm New Password",
                        type="password"
                    )

                    reset = st.form_submit_button(
                        "Reset Password",
                        type="primary",
                        use_container_width=True
                    )

                if reset:
                    if not 12 <= len(new_password) <= 128:
                        st.error(
                            "Password must contain 12-128 characters."
                        )

                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")

                    else:
                        updated = api_request(
                            f"/api/users/{selected_id}/password",
                            method="PATCH",
                            payload={"password": new_password}
                        )

                        if updated:
                            st.session_state.user_notice = (
                                "Password reset successfully."
                            )
                            st.rerun()

            st.caption("Administrator accounts are protected.")


@st.fragment(run_every="10s")
def validate_active_session():
    from time import monotonic

    token = st.session_state.get("token")

    if not token:
        return

    last_verified = st.session_state.get(
        "_last_auth_verified", 0
    )

    if monotonic() - last_verified < 5:
        return

    try:
        response = requests.get(
            f"{API_URL}/api/auth/me",
            headers={
                "Authorization": f"Bearer {token}"
            },
            timeout=15
        )

        if response.status_code in (401, 403):
            st.session_state.clear()
            st.session_state["token"] = None
            st.session_state["user"] = None
            st.session_state["signed_out"] = True
            st.rerun(scope="app")

        elif response.status_code == 200:
            st.session_state["_last_auth_verified"] = monotonic()

        else:
            st.session_state["_force_auth_check"] = True
            st.rerun(scope="app")

    except requests.RequestException:
        st.session_state["_force_auth_check"] = True
        st.rerun(scope="app")


def dashboard():
    if st.session_state.pop("_signout_requested", False):
        logout()

    from time import monotonic

    user = st.session_state.pop(
        "_initial_verified_user", None
    )
    force_auth_check = st.session_state.pop(
        "_force_auth_check", False
    )
    cached_user = st.session_state.get("user")
    last_verified = st.session_state.get(
        "_last_auth_verified", 0
    )

    if user is not None:
        st.session_state.user = user
        st.session_state["_last_auth_verified"] = monotonic()
    elif (
        not force_auth_check
        and cached_user is not None
        and monotonic() - last_verified < 10
    ):
        user = cached_user
    else:
        user = api_request("/api/auth/me")

        if user is None:
            st.stop()

        st.session_state.user = user
        st.session_state["_last_auth_verified"] = monotonic()

    validate_active_session()

    pages = {
        "Overview": overview,
        "Voice Calls": voice_calls,
        "Fraud Investigations": investigations,
        "Complaints": complaints,
        "Human Escalations": escalations,
        "Conversation Analytics": analytics
    }

    if user.get("role") == "Admin":
        pages["User Management"] = user_management

    with st.sidebar:
        st.html("""
        <div class="fs-brand">
            <div class="fs-brand-icon"><div class="fs-shield">✓</div></div>
            <div>
                <div class="fs-brand-name">FraudShield</div>
                <div class="fs-brand-sub">VOICE AI</div>
            </div>
        </div>
        """)
        st.divider()

        from html import escape

        name = escape(str(user.get("full_name", "User")))
        role = escape(str(user.get("role", "")))
        initials = escape("".join(
            word[0].upper()
            for word in str(user.get("full_name") or "User").split()[:2]
        ))

        st.html(f"""
        <div class="fs-profile">
            <div class="fs-avatar">{initials}</div>
            <div>
                <div class="fs-profile-name">{name}</div>
                <div class="fs-profile-role">{role}</div>
            </div>
        </div>
        """)

        st.divider()

        st.html(
            '<div class="fs-nav-heading">WORKSPACE</div>'
        )


        nav_icons = {
            "Overview": ":material/dashboard:",
            "Voice Calls": ":material/call:",
            "Fraud Investigations": ":material/policy:",
            "Complaints": ":material/assignment:",
            "Human Escalations": ":material/support_agent:",
            "Conversation Analytics": ":material/monitoring:",
            "User Management": ":material/manage_accounts:"
        }

        page_names = list(pages.keys())

        selected = st.query_params.get("page", "Overview")

        if selected not in page_names:
            selected = "Overview"

        def navigate_to(page):
            st.query_params["page"] = page

        for page in page_names:
            st.button(
                page,
                icon=nav_icons[page],
                key=f"fs_nav_{page}",
                type="primary" if selected == page else "secondary",
                use_container_width=True,
                on_click=navigate_to,
                args=(page,)
            )

        st.divider()

        st.button(
            "Sign Out",
            icon=":material/logout:",
            key="fs_signout",
            width="stretch",
            on_click=request_signout
        )

    if st.query_params.get("page") != selected:
        st.query_params["page"] = selected

    page_key = "fs_page_" + selected.lower().replace(" ", "_")

    with st.container(key=page_key):
        pages[selected]()

    st.divider()
    st.caption(
        "Simulation environment. "
        "No real banking complaints or transactions "
        "are processed."
    )


if (
    not st.session_state.get("token")
    and not st.session_state.get("signed_out", False)
):
    browser_token = st.context.cookies.get(
        "fraudshield_session"
    )

    if browser_token:
        try:
            response = requests.get(
                f"{API_URL}/api/auth/me",
                headers={
                    "Authorization": f"Bearer {browser_token}"
                },
                timeout=10
            )

            if response.status_code == 200:
                st.session_state.token = browser_token
                st.session_state.user = response.json()
                st.session_state["_initial_verified_user"] = (
                    st.session_state.user
                )

        except requests.RequestException:
            st.error("Authentication service unavailable.")
            st.stop()

if st.session_state.get("token"):
    dashboard()
else:
    login_page()
