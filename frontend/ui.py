import os
import streamlit as st
import requests
import datetime

API_URL = "http://127.0.0.1:8080"

# ─── THEME CONFIGURATION ──────────────────────────────────────────────────────
THEMES = {
    "Dark Theme": {
        "bg": "#0d1117", "sidebar": "#161b22", "text": "#c9d1d9", "heading": "#f0f6fc",
        "border": "#30363d", "accent": "#1f6feb", "accent_hover": "#388bfd",
        "card": "#161b22", "user_msg_bg": "#1f6feb", "user_msg_txt": "#ffffff", "bot_msg_bg": "#21262d",
        "input_bg": "#0d1117", "success": "#3fb950", "warning": "#d29922", "danger": "#f85149"
    },
    "Dark Knight": {
        "bg": "#000000", "sidebar": "#0a0a0a", "text": "#a0a0a0", "heading": "#ffffff",
        "border": "#222222", "accent": "#333333", "accent_hover": "#444444",
        "card": "#111111", "user_msg_bg": "#333333", "user_msg_txt": "#ffffff", "bot_msg_bg": "#111111",
        "input_bg": "#000000", "success": "#4caf50", "warning": "#ff9800", "danger": "#f44336"
    },
    "Coffee": {
        "bg": "#3E2723", "sidebar": "#4E342E", "text": "#D7CCC8", "heading": "#EFEBE9",
        "border": "#5D4037", "accent": "#8D6E63", "accent_hover": "#A1887F",
        "card": "#4E342E", "user_msg_bg": "#8D6E63", "user_msg_txt": "#ffffff", "bot_msg_bg": "#5D4037",
        "input_bg": "#3E2723", "success": "#81C784", "warning": "#FFB74D", "danger": "#E57373"
    },
    "Beige": {
        "bg": "#F5F5DC", "sidebar": "#EBEBCD", "text": "#5D4037", "heading": "#3E2723",
        "border": "#D7CCC8", "accent": "#8D6E63", "accent_hover": "#A1887F",
        "card": "#EFEFDD", "user_msg_bg": "#8D6E63", "user_msg_txt": "#ffffff", "bot_msg_bg": "#EFEFDD",
        "input_bg": "#F5F5DC", "success": "#4CAF50", "warning": "#FF9800", "danger": "#F44336"
    },
    "Cream": {
        "bg": "#FFFDD0", "sidebar": "#FFF8DC", "text": "#4F4F4F", "heading": "#1C1C1C",
        "border": "#EAE5C6", "accent": "#D4AF37", "accent_hover": "#E6C200",
        "card": "#FFF8DC", "user_msg_bg": "#D4AF37", "user_msg_txt": "#ffffff", "bot_msg_bg": "#FDF5E6",
        "input_bg": "#FFFDD0", "success": "#4CAF50", "warning": "#FF9800", "danger": "#F44336"
    },
    "White": {
        "bg": "#FFFFFF", "sidebar": "#F9F9FB", "text": "#333333", "heading": "#000000",
        "border": "#EAEAEA", "accent": "#000000", "accent_hover": "#333333",
        "card": "#FFFFFF", "user_msg_bg": "#000000", "user_msg_txt": "#ffffff", "bot_msg_bg": "#F2F2F7",
        "input_bg": "#FFFFFF", "success": "#4CAF50", "warning": "#FF9800", "danger": "#F44336"
    }
}

# ─── PAGE CONFIGURATION ───────────────────────────────────────────────────────
_logo_path = os.path.join(os.path.dirname(__file__), "logo.png")
_page_icon = _logo_path if os.path.exists(_logo_path) else "⚡"
st.set_page_config(
    page_title="Knowledge Workspace",
    page_icon=_page_icon,
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── STATE INITIALIZATION ─────────────────────────────────────────────────────
if "theme" not in st.session_state:
    st.session_state["theme"] = "Dark Theme"
if "current_view" not in st.session_state:
    st.session_state["current_view"] = "chat"
if "chat_session_id" not in st.session_state:
    st.session_state["chat_session_id"] = None
if "messages" not in st.session_state:
    st.session_state["messages"] = []

t = THEMES[st.session_state["theme"]]

# ─── DYNAMIC CSS PARSER ───────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

.stApp, .main {{ background-color: {t['bg']} !important; color: {t['text']} !important; font-family: 'Inter', sans-serif; }}
[data-testid="stSidebar"] {{ background-color: {t['sidebar']} !important; border-right: 1px solid {t['border']} !important; }}
#MainMenu {{visibility: hidden;}} 
[data-testid="stHeader"] {{ background: transparent !important; box-shadow: none !important; }}
[data-testid="stToolbar"] {{ display: none !important; }}

h1, h2, h3, h4, h5 {{ color: {t['heading']} !important; font-family: 'Inter', sans-serif !important; font-weight: 600; }}
p, span, div {{ color: {t['text']}; font-family: 'Inter', sans-serif; }}

/* Buttons */
.stButton > button {{
    background-color: transparent !important; color: {t['text']} !important;
    border: 1px solid {t['border']} !important; border-radius: 6px !important;
    font-size: 14px !important; font-weight: 500 !important;
    padding: 6px 12px !important; transition: all 0.2s ease !important;
}}
.stButton > button:hover {{ border-color: {t['accent']} !important; color: {t['heading']} !important; box-shadow: 0 4px 12px rgba(0,0,0,0.1); transform: translateY(-1px); }}
.stButton > button:active {{ transform: scale(0.98) !important; }}

/* Chat UI */
div[data-testid="stChatInput"] {{ background: {t['input_bg']} !important; border: 1px solid {t['border']} !important; border-radius: 8px !important; box-shadow: 0 4px 12px rgba(0,0,0,0.05) !important; }}
div[data-testid="stChatInput"] textarea {{ color: {t['text']} !important; }}

[data-testid="chat-message-user"] {{
    background-color: {t['user_msg_bg']} !important; border: 1px solid {t['border']};
    border-radius: 12px; color: {t['user_msg_txt']} !important; margin-left: auto; max-width: 80%;
    box-shadow: 0 2px 6px rgba(0,0,0,0.05); padding: 5px 15px; margin-bottom: 10px;
    animation: fadeIn 0.3s ease-in-out;
}}
[data-testid="chat-message-user"] div, [data-testid="chat-message-user"] p, [data-testid="chat-message-user"] span {{
    color: {t['user_msg_txt']} !important;
}}

[data-testid="chat-message-assistant"] {{
    background-color: {t['bot_msg_bg']} !important; border: 1px solid {t['border']};
    border-radius: 12px; color: {t['text']} !important; margin-right: auto; max-width: 80%;
    box-shadow: 0 2px 6px rgba(0,0,0,0.05); padding: 5px 15px; margin-bottom: 10px;
    animation: fadeIn 0.3s ease-in-out;
}}

/* Expanders */
[data-testid="stExpander"] {{ border: none !important; background: transparent !important; margin-bottom: -10px !important; }}
[data-testid="stExpander"] summary {{ background: transparent !important; color: {t['heading']} !important; font-weight: 600 !important; font-size: 14px !important; letter-spacing: 0.5px; }}
[data-testid="stExpander"] summary:hover {{ color: {t['accent']} !important; }}

/* Cards */
.card {{
    border: 1px solid {t['border']}; border-radius: 8px; padding: 24px;
    background: {t['card']}; box-shadow: 0 4px 12px rgba(0,0,0,0.05);
    margin-bottom: 24px; transition: transform 0.2s ease, box-shadow 0.2s ease;
}}
.card:hover {{ box-shadow: 0 8px 24px rgba(0,0,0,0.1); }}

/* Alert cards */
.alert-card {{
    border: 1px solid {t['warning']}; border-radius: 8px; padding: 16px;
    background: {t['card']}; margin-bottom: 12px;
    border-left: 4px solid {t['warning']};
    animation: slideIn 0.4s ease-out;
}}
.alert-card-danger {{
    border: 1px solid {t['danger']}; border-radius: 8px; padding: 16px;
    background: {t['card']}; margin-bottom: 12px;
    border-left: 4px solid {t['danger']};
    animation: slideIn 0.4s ease-out;
}}

/* Flashcard */
.flashcard {{
    border: 1px solid {t['accent']}; border-radius: 12px; padding: 28px;
    background: {t['card']}; text-align: center;
    box-shadow: 0 8px 24px rgba(0,0,0,0.1); margin-bottom: 16px;
    min-height: 120px; display: flex; align-items: center; justify-content: center;
}}

/* Metric card */
.metric-card {{
    border: 1px solid {t['border']}; border-radius: 8px; padding: 16px;
    background: {t['card']}; text-align: center;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}}

@keyframes fadeIn {{
    from {{ opacity: 0; transform: translateY(10px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes slideIn {{
    from {{ opacity: 0; transform: translateX(-20px); }}
    to {{ opacity: 1; transform: translateX(0); }}
}}
</style>
""", unsafe_allow_html=True)

# ─── API HANDLERS ─────────────────────────────────────────────────────────────
def switch_view(view: str):
    st.session_state["current_view"] = view

def new_chat():
    st.session_state["chat_session_id"] = None
    st.session_state["messages"] = []
    st.session_state["current_view"] = "chat"

def get_sessions():
    if "user_id" in st.session_state:
        r = requests.get(f"{API_URL}/sessions/", params={"user_id": st.session_state["user_id"]})
        if r.status_code == 200: return r.json()
    return []

def get_folders():
    if "user_id" in st.session_state:
        r = requests.get(f"{API_URL}/folders/", params={"user_id": st.session_state["user_id"]})
        if r.status_code == 200: return r.json()
    return []

sessions = get_sessions()
folders = get_folders()

# ─── LOGIN SCREEN (pre-auth, centered, sidebar hidden) ────────────────────────
if "user_name" not in st.session_state:
    st.markdown("<style>[data-testid='stSidebar']{display:none}</style>", unsafe_allow_html=True)
    st.markdown("<div style='height:10vh'></div>", unsafe_allow_html=True)
    _, col, _ = st.columns([1, 1.2, 1])
    with col:
        if os.path.exists(_logo_path):
            st.image(_logo_path, width=110)
        st.markdown(f"""
        <h1 style='font-size:26px;font-weight:700;margin:14px 0 4px;color:{t['heading']};'>Personal Knowledge AI</h1>
        <p style='color:{t['text']};font-size:14px;margin-bottom:24px;'>Sign in to access your workspace.</p>
        """, unsafe_allow_html=True)
        uname = st.text_input("Username", placeholder="Enter your username...", label_visibility="collapsed")
        if st.button("Continue →", use_container_width=True):
            if not uname.strip():
                st.warning("Please enter a username.")
            else:
                try:
                    r = requests.get(f"{API_URL}/users/login", params={"username": uname}, timeout=5)
                    if r.status_code == 200:
                        st.session_state["user_id"] = r.json()["id"]
                        st.session_state["user_name"] = r.json()["username"]
                        st.rerun()
                    elif r.status_code == 404:
                        r2 = requests.post(f"{API_URL}/users/", params={"username": uname, "email": f"{uname}@mail.com"}, timeout=5)
                        if r2.status_code == 200:
                            st.session_state["user_id"] = r2.json()["id"]
                            st.session_state["user_name"] = r2.json()["username"]
                            st.rerun()
                        else:
                            st.error(f"Could not create account. Server responded: {r2.status_code}")
                    else:
                        st.error(f"Unexpected response from server: {r.status_code}")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot reach the backend. Make sure `python run.py` is running on port 8000.")
                except requests.exceptions.Timeout:
                    st.error("Request timed out. The backend may be slow or unresponsive.")
        st.markdown(f"<p style='font-size:11px;color:{t['text']};opacity:0.6;margin-top:14px;text-align:center;'>Personal Knowledge AI &nbsp;·&nbsp; All rights reserved.</p>", unsafe_allow_html=True)
    st.stop()

# ─── SIDEBAR (post-login) ──────────────────────────────────────────────────────
with st.sidebar:
    # Logo row
    lc, nc = st.columns([1, 3])
    with lc:
        if os.path.exists(_logo_path):
            st.image(_logo_path, width=44)
    with nc:
        st.markdown(f"<div style='padding-top:10px;font-size:13px;font-weight:700;color:{t['heading']};'>Knowledge AI</div>", unsafe_allow_html=True)

    st.markdown("---")

    # User profile chip
    uname_display = st.session_state.get("user_name", "User")
    initials = uname_display[0].upper()
    st.markdown(f"""
    <div style='display:flex;align-items:center;gap:10px;padding:4px 0 14px;'>
        <div style='width:32px;height:32px;border-radius:50%;background:{t['accent']};color:#fff;
                    display:flex;align-items:center;justify-content:center;font-weight:700;font-size:14px;flex-shrink:0;'>{initials}</div>
        <div>
            <div style='font-weight:600;font-size:14px;color:{t['heading']};'>{uname_display}</div>
            <div style='font-size:11px;color:{t['text']};opacity:0.65;'>Personal Workspace</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("＋ New Conversation", use_container_width=True):
        new_chat()

    st.markdown("---")

    # Navigation expanders
    with st.expander("📚 Subjects & Projects", expanded=True):
        if st.button("⚙️ Manage Workspaces", use_container_width=True): switch_view("folders")
        for f in folders:
            is_active = (st.session_state.get("folder_id") == f["id"])
            icon = "🔹" if is_active else "📁"
            if st.button(f"{icon} {f['name']}", key=f"fld_{f['id']}", use_container_width=True):
                st.session_state["folder_id"] = f["id"]
                switch_view("chat")

    with st.expander("💬 Chat History", expanded=True):
        if not sessions:
            st.caption("No history yet.")
        for s in reversed(sessions[-8:]):
            label = s["title"][:24] + "..." if len(s["title"]) > 24 else s["title"]
            if st.button(f"▪ {label}", key=f"sess_{s['id']}", use_container_width=True):
                st.session_state["chat_session_id"] = s["id"]
                r = requests.get(f"{API_URL}/sessions/{s['id']}/messages")
                if r.status_code == 200:
                    st.session_state["messages"] = [{"role": m["role"], "content": m["content"]} for m in r.json()]
                switch_view("chat")

    with st.expander("⚡ Intelligence Suite", expanded=True):
        if st.button("🧠 Knowledge Graph", use_container_width=True): switch_view("graph")
        if st.button("📊 Coverage Map", use_container_width=True): switch_view("gap_analysis")
        if st.button("🎯 Knowledge Assessment", use_container_width=True): switch_view("quiz")
        if st.button("🃏 Flashcards (SM-2)", use_container_width=True): switch_view("flashcards")
        if st.button("💼 Career Gap Engine", use_container_width=True): switch_view("career_gap")
        if st.button("💾 Export Archives", use_container_width=True): switch_view("export")

    st.markdown("---")

    # Settings expander (bottom)
    with st.expander("⚙️ Settings", expanded=False):
        st.markdown(f"<div style='font-size:12px;color:{t['text']};margin-bottom:6px;'>Appearance</div>", unsafe_allow_html=True)
        sel_theme = st.selectbox("Theme", options=list(THEMES.keys()),
                                  index=list(THEMES.keys()).index(st.session_state["theme"]),
                                  label_visibility="collapsed")
        if sel_theme != st.session_state["theme"]:
            st.session_state["theme"] = sel_theme
            st.rerun()
        if st.button("Sign Out", use_container_width=True):
            for k in ["user_id", "user_name", "folder_id", "chat_session_id", "messages", "quiz"]:
                st.session_state.pop(k, None)
            st.rerun()


# ─── PROACTIVE INSIGHTS BANNER (shown on chat view when a workspace is active) ─
def render_proactive_alerts():
    """Renders proactive AI alerts at the top of the chat view."""
    if "folder_id" not in st.session_state:
        return
    try:
        r = requests.get(f"{API_URL}/insights/proactive", params={
            "folder_id": st.session_state["folder_id"],
            "user_id": st.session_state["user_id"]
        }, timeout=3)
        if r.status_code == 200:
            data = r.json()
            alerts = data.get("alerts", [])
            if alerts:
                for alert in alerts[:3]:  # Show max 3
                    card_class = "alert-card-danger" if alert["type"] == "contradiction" else "alert-card"
                    st.markdown(f"""
                    <div class='{card_class}'>
                        <div style='font-weight:600;font-size:14px;color:{t['heading']};'>{alert['icon']} {alert['title']}</div>
                        <div style='font-size:13px;color:{t['text']};margin-top:4px;'>{alert['detail']}</div>
                    </div>
                    """, unsafe_allow_html=True)
            
            # Show concept/coverage metrics inline
            if data.get("concept_count", 0) > 0:
                mc1, mc2, mc3 = st.columns(3)
                with mc1:
                    st.markdown(f"<div class='metric-card'><div style='font-size:24px;font-weight:700;color:{t['accent']};'>{data['concept_count']}</div><div style='font-size:11px;color:{t['text']};'>Concepts Mapped</div></div>", unsafe_allow_html=True)
                with mc2:
                    st.markdown(f"<div class='metric-card'><div style='font-size:24px;font-weight:700;color:{t['success']};'>{data['coverage_pct']}%</div><div style='font-size:11px;color:{t['text']};'>Coverage</div></div>", unsafe_allow_html=True)
                with mc3:
                    st.markdown(f"<div class='metric-card'><div style='font-size:24px;font-weight:700;color:{t['danger']};'>{data['contradiction_count']}</div><div style='font-size:11px;color:{t['text']};'>Conflicts</div></div>", unsafe_allow_html=True)
    except Exception:
        pass  # Non-blocking — proactive alerts are best-effort


# ─── MAIN AREA VIEWS ──────────────────────────────────────────────────────────
view = st.session_state["current_view"]

if view == "chat":
    if not st.session_state["messages"]:
        time_of_day = "Good evening"
        hour = datetime.datetime.now().hour
        if hour < 12: time_of_day = "Good morning"
        elif hour < 17: time_of_day = "Good afternoon"
        name = st.session_state.get("user_name", "User")
        
        st.markdown(f"<h1 style='font-size: 38px; font-weight: 700; margin-top:20px; line-height: 1.2;'>{time_of_day}, {name}.</h1>", unsafe_allow_html=True)
        st.markdown(f"<p style='font-size: 16px; margin-bottom: 20px; color:{t['text']};'>Select a workspace context and start querying your knowledge base.</p>", unsafe_allow_html=True)
        
        # Proactive AI alerts
        render_proactive_alerts()
    else:
        for msg in st.session_state["messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
    
    # Socratic mode toggle
    socratic = st.toggle("🎓 Socratic Mode", help="I'll challenge your thinking before explaining.")
    if prompt := st.chat_input("Message your knowledge base..."):
        if "user_id" not in st.session_state:
            st.error("Authentication required.")
        elif "folder_id" not in st.session_state:
            st.warning("Please select a Workspace from the Subjects & Projects menu first.")
        else:
            st.session_state["messages"].append({"role": "user", "content": prompt})
            with st.chat_message("user"): st.markdown(prompt)

            with st.spinner("Processing..."):
                params = {
                    "user_id": st.session_state["user_id"],
                    "folder_id": st.session_state["folder_id"],
                    "query": prompt,
                    "socratic_mode": socratic
                }
                if st.session_state["chat_session_id"]:
                    params["session_id"] = st.session_state["chat_session_id"]
                
                r = requests.post(f"{API_URL}/chat/", params=params)
                if r.status_code == 200:
                    data = r.json()
                    st.session_state["chat_session_id"] = data["session_id"]
                    st.session_state["messages"].append({"role": "assistant", "content": data["answer"]})
                    with st.chat_message("assistant"): st.markdown(data["answer"])
                    st.rerun()

elif view == "folders":
    st.markdown("<h1>Workspace Management</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:{t['text']};'>Create discrete environments to index and contextualize your documents.</p>", unsafe_allow_html=True)
    
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("<h3>New Environment</h3>", unsafe_allow_html=True)
        new_name = st.text_input("Name (e.g., Quantum Physics, Project X)")
        if st.button("Initialize Context"):
            requests.post(f"{API_URL}/folders/", params={"name": new_name, "user_id": st.session_state["user_id"]})
            st.rerun()

    with col2:
        st.markdown("<h3>Active Context Tools</h3>", unsafe_allow_html=True)
        if folders:
            f_opts = {f['id']: f['name'] for f in folders}
            idx = 0
            if "folder_id" in st.session_state and st.session_state["folder_id"] in f_opts:
                idx = list(f_opts.keys()).index(st.session_state["folder_id"])
            
            fid = st.selectbox("Selected Workspace:", options=list(f_opts.keys()), format_func=lambda x: f_opts[x], index=idx)
            st.session_state["folder_id"] = fid

            if st.button("Delete Context Environment"):
                requests.delete(f"{API_URL}/folders/{fid}", params={"user_id": st.session_state["user_id"]})
                st.session_state.pop("folder_id", None)
                st.rerun()
        else:
            st.caption("No workspaces configured.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("### Document Ingestion")
    if "folder_id" in st.session_state:
        # Check for contradictions
        r_contra = requests.get(f"{API_URL}/insights/contradictions", params={"folder_id": st.session_state["folder_id"], "user_id": st.session_state["user_id"]})
        if r_contra.status_code == 200:
            c_data = r_contra.json()
            if c_data.get("contradictions"):
                st.markdown(f"<div class='alert-card-danger'>", unsafe_allow_html=True)
                st.markdown(f"<h4 style='color: {t['danger']};'>⚠️ Contradictions Detected</h4>", unsafe_allow_html=True)
                for c in c_data["contradictions"]:
                    st.markdown(f"**Concept Conflict:** {c.get('conflict')}")
                    st.markdown(f"- *{c.get('doc_a')}*: {c.get('claim_a')}")
                    st.markdown(f"- *{c.get('doc_b')}*: {c.get('claim_b')}")
                    st.markdown("---")
                st.markdown("</div>", unsafe_allow_html=True)

        uploaded = st.file_uploader("Upload references (PDF, DOCX, TXT)", type=['pdf','txt','docx'])
        if st.button("Process & Index Data"):
            if uploaded:
                with st.spinner("Extracting & indexing..."):
                    files = {"file": (uploaded.name, uploaded.getvalue(), uploaded.type)}
                    data = {"user_id": st.session_state["user_id"], "folder_id": st.session_state["folder_id"]}
                    r_upl = requests.post(f"{API_URL}/upload/", files=files, data=data)
                    st.success(f"{uploaded.name} successfully indexed.")
                    
                    try:
                        upl_data = r_upl.json()
                        if upl_data.get("ai_observation"):
                            st.info(f"**🤖 AI Observation:** {upl_data['ai_observation']}")
                    except Exception:
                        pass
    else:
        st.warning("Activate a workspace context above first.")

elif view == "quiz":
    st.markdown("<h1>🎯 Knowledge Assessment</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:{t['text']};'>Evaluate retention based on the current active workspace.</p>", unsafe_allow_html=True)

    if "folder_id" not in st.session_state:
        st.warning("Workspace context required. Activate a context first via the Sidebar.")
    else:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        topic = st.text_input("Topical Focus")
        num_q = st.slider("Evaluation Depth (Questions)", 3, 10, 5)
        
        if st.button("Generate Matrix"):
            with st.spinner("Compiling..."):
                r = requests.post(f"{API_URL}/quiz/", params={
                    "user_id": st.session_state["user_id"],
                    "folder_id": st.session_state["folder_id"],
                    "topic": topic, "num_questions": num_q
                })
                if r.status_code == 200:
                    st.session_state["quiz"] = r.json().get("quiz", [])
        st.markdown("</div>", unsafe_allow_html=True)

        if "quiz" in st.session_state and st.session_state["quiz"]:
            for i, q in enumerate(st.session_state["quiz"], 1):
                st.markdown(f"<div class='card'>", unsafe_allow_html=True)
                st.markdown(f"<h4>Question {i}: {q.get('question', '')}</h4>", unsafe_allow_html=True)
                opts = q.get("options", [])
                chosen = st.radio("Select input:", opts, key=f"q_{i}", label_visibility="collapsed")
                if st.button(f"Submit", key=f"btn_{i}"):
                    if chosen == q.get("answer"): st.success(f"✓ Correct. Confirmed: {q.get('answer')}")
                    else: st.error(f"✗ Error. Expected: {q.get('answer')}")
                st.markdown("</div>", unsafe_allow_html=True)

elif view == "export":
    st.markdown("<h1>💾 System Archives</h1>", unsafe_allow_html=True)
    if sessions:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        s_opts = {s["id"]: s["title"] for s in sessions}
        s_id = st.selectbox("Target Log", list(s_opts.keys()), format_func=lambda x: s_opts[x])
        if st.button("Prepare File"):
            r = requests.get(f"{API_URL}/sessions/{s_id}/export")
            if r.status_code == 200:
                st.download_button("Download Transcript (.txt)", data=r.text, file_name=f"log_{s_id}.txt")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.info("System logs empty.")

elif view == "graph":
    st.markdown("<h1>🧠 Knowledge Graph</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:{t['text']};'>Live semantic concept map built from your uploaded documents.</p>", unsafe_allow_html=True)
    if "folder_id" not in st.session_state:
        st.warning("Activate a workspace context first.")
    else:
        try:
            from streamlit_agraph import agraph, Node, Edge, Config
            r = requests.get(f"{API_URL}/graph/data", params={"user_id": st.session_state["user_id"], "folder_id": st.session_state["folder_id"]})
            if r.status_code == 200:
                data = r.json()
                nodes = [Node(id=n["id"], label=n["label"], size=n.get("val", 10)*2, color=t['accent']) for n in data.get("nodes", [])]
                edges = [Edge(source=e["source"], target=e["target"], label=e.get("label", "")) for e in data.get("links", [])]
                config = Config(width=900, height=650, directed=True, nodeHighlightBehavior=True, highlightColor="#F7A7A6", collapsible=True, node={'labelProperty': 'label'})
                
                if not nodes:
                    st.info("No concepts found in this workspace yet. Upload some documents to see the graph grow!")
                else:
                    st.markdown(f"<div class='metric-card' style='display:inline-block;margin-bottom:16px;'><span style='font-weight:600;color:{t['heading']};'>{len(nodes)} Concepts</span> · <span style='color:{t['text']};'>{len(edges)} Relationships</span></div>", unsafe_allow_html=True)
                    return_value = agraph(nodes=nodes, edges=edges, config=config)
        except ImportError:
            st.error("Install `streamlit-agraph` to view the Knowledge Graph: `pip install streamlit-agraph`")

elif view == "gap_analysis":
    st.markdown("<h1>📊 Coverage Map</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:{t['text']};'>Concepts in your documents vs concepts you have explored in chat.</p>", unsafe_allow_html=True)
    
    if "folder_id" not in st.session_state:
        st.warning("Activate a workspace context first.")
    else:
        r = requests.get(f"{API_URL}/insights/gap-analysis", params={"user_id": st.session_state["user_id"], "folder_id": st.session_state["folder_id"]})
        if r.status_code == 200:
            data = r.json()
            
            st.progress(data["coverage_pct"] / 100.0)
            st.markdown(f"**Coverage: {data['coverage_pct']}%**")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"### ✅ Explored Concepts ({len(data.get('explored', []))})")
                for c in data.get("explored", []):
                    st.markdown(f"- {c.title()}")
            with col2:
                st.markdown(f"### ❌ Gaps Identified ({len(data.get('gaps', []))})")
                for c in data.get("gaps", []):
                    st.markdown(f"- {c.title()}")


# ─── NEW: FLASHCARDS VIEW (Spaced Repetition with SM-2) ──────────────────────
elif view == "flashcards":
    st.markdown("<h1>🃏 Spaced Repetition Flashcards</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:{t['text']};'>Auto-generated flashcards with SM-2 scheduling for optimal retention.</p>", unsafe_allow_html=True)

    if "folder_id" not in st.session_state:
        st.warning("Activate a workspace context first.")
    else:
        # Generate new flashcards
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("<h3>Generate Flashcards</h3>", unsafe_allow_html=True)
        num_cards = st.slider("Number of flashcards", 3, 15, 5)
        if st.button("🧠 Generate from Documents", use_container_width=True):
            with st.spinner("AI is creating flashcards from your documents..."):
                r = requests.post(f"{API_URL}/flashcards/generate", params={
                    "user_id": st.session_state["user_id"],
                    "folder_id": st.session_state["folder_id"],
                    "num_cards": num_cards
                })
                if r.status_code == 200:
                    cards = r.json().get("flashcards", [])
                    st.success(f"✅ Generated {len(cards)} flashcards!")
                else:
                    st.error("Failed to generate flashcards. Make sure documents are uploaded.")
        st.markdown("</div>", unsafe_allow_html=True)

        # Review due flashcards
        st.markdown("### 📅 Due for Review")
        r_due = requests.get(f"{API_URL}/flashcards/due", params={
            "user_id": st.session_state["user_id"],
            "folder_id": st.session_state["folder_id"]
        })
        
        if r_due.status_code == 200:
            due_cards = r_due.json().get("flashcards", [])
            if not due_cards:
                st.info("🎉 No flashcards due for review! Generate some or check back later.")
            else:
                st.markdown(f"**{len(due_cards)} card(s) due for review**")
                for card in due_cards:
                    st.markdown(f"<div class='flashcard'><div style='font-size:18px;font-weight:600;color:{t['heading']};'>{card['question']}</div></div>", unsafe_allow_html=True)
                    
                    with st.expander("Reveal Answer", expanded=False):
                        st.markdown(f"**{card['answer']}**")
                        st.markdown(f"<p style='font-size:12px;color:{t['text']};opacity:0.6;'>Reviewed {card['repetitions']} time(s) · Next in {card['interval']} day(s)</p>", unsafe_allow_html=True)
                        
                        # Review buttons
                        rc1, rc2, rc3, rc4 = st.columns(4)
                        with rc1:
                            if st.button("😰 Again", key=f"fc_0_{card['id']}"):
                                requests.post(f"{API_URL}/flashcards/{card['id']}/review", params={"quality": 1, "user_id": st.session_state["user_id"]})
                                st.rerun()
                        with rc2:
                            if st.button("😐 Hard", key=f"fc_2_{card['id']}"):
                                requests.post(f"{API_URL}/flashcards/{card['id']}/review", params={"quality": 3, "user_id": st.session_state["user_id"]})
                                st.rerun()
                        with rc3:
                            if st.button("😊 Good", key=f"fc_4_{card['id']}"):
                                requests.post(f"{API_URL}/flashcards/{card['id']}/review", params={"quality": 4, "user_id": st.session_state["user_id"]})
                                st.rerun()
                        with rc4:
                            if st.button("🤩 Easy", key=f"fc_5_{card['id']}"):
                                requests.post(f"{API_URL}/flashcards/{card['id']}/review", params={"quality": 5, "user_id": st.session_state["user_id"]})
                                st.rerun()

        # Show all flashcards
        with st.expander("📋 All Flashcards in this Workspace"):
            r_all = requests.get(f"{API_URL}/flashcards/all", params={
                "user_id": st.session_state["user_id"],
                "folder_id": st.session_state["folder_id"]
            })
            if r_all.status_code == 200:
                all_cards = r_all.json().get("flashcards", [])
                if not all_cards:
                    st.caption("No flashcards yet. Generate some!")
                else:
                    for card in all_cards:
                        st.markdown(f"**Q:** {card['question']}")
                        st.markdown(f"**A:** {card['answer']}")
                        st.caption(f"Reviews: {card['repetitions']} | Next: {card['next_review'][:10]}")
                        st.markdown("---")


# ─── NEW: CAREER GAP ENGINE VIEW ─────────────────────────────────────────────
elif view == "career_gap":
    st.markdown("<h1>💼 Career Gap Engine</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:{t['text']};'>Upload your resume to a workspace, then paste a Job Description. The AI will semantically compare them and produce a skill gap report with a 4-week roadmap.</p>", unsafe_allow_html=True)

    if "folder_id" not in st.session_state:
        st.warning("Activate a workspace with your resume uploaded first.")
    else:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("<h3>Paste Job Description</h3>", unsafe_allow_html=True)
        jd_text = st.text_area("Job Description", height=200, placeholder="Paste the full Job Description here...")
        
        if st.button("🔍 Analyze Gap", use_container_width=True):
            if not jd_text.strip():
                st.warning("Please paste a Job Description first.")
            else:
                with st.spinner("Analyzing resume vs JD... This may take 10-20 seconds."):
                    r = requests.post(f"{API_URL}/career/gap-engine", 
                        params={"folder_id": st.session_state["folder_id"], "user_id": st.session_state["user_id"]},
                        data={"jd_text": jd_text}
                    )
                    if r.status_code == 200:
                        st.session_state["career_gap_result"] = r.json()
                    else:
                        st.error(f"Analysis failed: {r.text}")
        st.markdown("</div>", unsafe_allow_html=True)

        # Render results
        if "career_gap_result" in st.session_state:
            gap = st.session_state["career_gap_result"]
            
            # Match percentage
            match_pct = gap.get("match_percentage", 0)
            color = t['success'] if match_pct >= 70 else (t['warning'] if match_pct >= 40 else t['danger'])
            st.markdown(f"<div class='metric-card' style='margin:16px 0;'><div style='font-size:48px;font-weight:700;color:{color};'>{match_pct}%</div><div style='font-size:14px;color:{t['text']};'>Match Score</div></div>", unsafe_allow_html=True)
            
            # Summary
            st.markdown(f"<div class='card'><p style='font-size:15px;color:{t['text']};'>{gap.get('summary', '')}</p></div>", unsafe_allow_html=True)
            
            # Skill columns
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"### ✅ Strong Skills")
                for s in gap.get("strong_skills", []):
                    st.markdown(f"- {s}")
            with col2:
                st.markdown(f"### ⚠️ Weak Skills")
                for s in gap.get("weak_skills", []):
                    st.markdown(f"- {s}")
            with col3:
                st.markdown(f"### ❌ Missing Skills")
                for s in gap.get("missing_skills", []):
                    st.markdown(f"- {s}")
            
            # 4-week roadmap
            roadmap = gap.get("roadmap", [])
            if roadmap:
                st.markdown("---")
                st.markdown("## 🗺️ 4-Week Roadmap")
                for week in roadmap:
                    st.markdown(f"<div class='card'>", unsafe_allow_html=True)
                    st.markdown(f"<h4>Week {week.get('week', '?')}: {week.get('focus', '')}</h4>", unsafe_allow_html=True)
                    for action in week.get("actions", []):
                        st.markdown(f"- {action}")
                    st.markdown("</div>", unsafe_allow_html=True)
