"""
app.py — Exadata DBA Simulator (Streamlit · Light Theme)
Run with:  streamlit run app.py
"""

import streamlit as st
import copy, random
from datetime import datetime

# ── Must be first ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Exadata DBA Simulator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

from simulator_engine import (
    DEFAULT_STATE,
    LEARN_DB,
    GUIDED_LABS,
    FAULT_DEFS,
    get_command_output,
)
import ai_client

# ══════════════════════════════════════════════════════════════════════════════
# CUSTOM CSS  (light Oracle theme)
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── Oracle brand colours ── */
:root {
    --oracle-red:   #C74634;
    --oracle-dark:  #1a1a2e;
    --term-bg:      #1e2130;
    --term-green:   #4ec94e;
    --card-border:  #e0e4ea;
    --card-bg:      #ffffff;
    --success:      #1a7f37;
    --warning:      #9a6700;
    --info:         #0969da;
}

/* ── App chrome ── */
.stApp { background-color: #f4f6f9; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid #e0e4ea;
}

/* ── Hide default hamburger decoration ── */
#MainMenu, footer { visibility: hidden; }

/* ── Oracle header banner ── */
.oracle-header {
    background: linear-gradient(135deg, #C74634 0%, #9b2226 100%);
    color: white;
    padding: 18px 24px;
    border-radius: 10px;
    margin-bottom: 20px;
}
.oracle-header h1 { margin: 0; font-size: 22px; font-weight: 700; }
.oracle-header p  { margin: 4px 0 0; opacity: 0.85; font-size: 13px; }

/* ── Metric cards ── */
.metric-card {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 10px;
    border-left: 4px solid #C74634;
}
.metric-card.green  { border-left-color: #1a7f37; }
.metric-card.orange { border-left-color: #bc4c00; }
.metric-card.red    { border-left-color: #C74634; }
.metric-card.blue   { border-left-color: #0969da; }
.metric-card h3     { margin: 0 0 4px; font-size: 12px; color: #57606a; text-transform: uppercase; letter-spacing: 0.5px; }
.metric-card .val   { font-size: 26px; font-weight: 700; color: #1a1a2e; }
.metric-card .sub   { font-size: 12px; color: #57606a; margin-top: 2px; }

/* ── Cell status cards ── */
.cell-card {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 8px;
}
.cell-card.online   { border-left: 4px solid #1a7f37; }
.cell-card.degraded { border-left: 4px solid #bc4c00; }
.cell-card.offline  { border-left: 4px solid #C74634; background: #fff8f7; }
.cell-card h4 { margin: 0 0 6px; font-size: 14px; }
.cell-card table { width: 100%; font-size: 12px; border-collapse: collapse; }
.cell-card td { padding: 2px 4px; }
.cell-card td:first-child { color: #57606a; width: 50%; }

/* ── Terminal ── */
.terminal-box {
    background: #1e2130;
    border-radius: 8px;
    padding: 16px;
    font-family: 'Cascadia Code', 'SF Mono', 'Courier New', monospace;
    font-size: 13px;
    min-height: 340px;
    max-height: 460px;
    overflow-y: auto;
    color: #abb2bf;
    border: 1px solid #333;
}
.term-prompt { color: #61afef; }
.term-cmd    { color: #e5c07b; }
.term-output { color: #abb2bf; }
.term-ok     { color: #98c379; }
.term-warn   { color: #e5c07b; }
.term-err    { color: #e06c75; }
.term-header { color: #c678dd; }

/* ── Learn panel ── */
.learn-panel {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 10px;
    padding: 18px;
    height: 100%;
}
.learn-panel h3 { color: #C74634; margin: 0 0 12px; font-size: 15px; }
.learn-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 600;
    margin: 2px;
}
.badge-beginner    { background: #dafbe1; color: #1a7f37; }
.badge-intermediate{ background: #fff3cd; color: #9a6700; }
.badge-advanced    { background: #ffd6cc; color: #9b2226; }
.badge-health      { background: #dbeafe; color: #0969da; }
.badge-perf        { background: #f3e8ff; color: #6e40c9; }

/* ── Lab step card ── */
.lab-step {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 10px;
    padding: 18px 20px;
    margin-bottom: 14px;
    border-left: 4px solid #C74634;
}
.lab-step.done { border-left-color: #1a7f37; background: #f9fef9; }
.lab-step h4 { margin: 0 0 6px; font-size: 15px; }
.lab-step .scenario { color: #57606a; font-size: 13px; font-style: italic; margin-bottom: 10px; }

/* ── Fault card ── */
.fault-card {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 10px;
}
.fault-card.active { background: #fff8f7; border-color: #C74634; }
.fault-sev-CRITICAL { color: #C74634; font-weight: 700; }
.fault-sev-WARNING  { color: #9a6700; font-weight: 600; }

/* ── Architecture component cards ── */
.arch-card {
    background: #ffffff;
    border: 1px solid #e0e4ea;
    border-radius: 10px;
    padding: 16px;
    cursor: pointer;
    transition: all 0.15s;
    text-align: center;
    margin-bottom: 8px;
}
.arch-card:hover { border-color: #C74634; box-shadow: 0 2px 8px rgba(199,70,52,0.15); }
.arch-card .arch-icon { font-size: 28px; }
.arch-card h4 { margin: 6px 0 2px; font-size: 13px; color: #1a1a2e; }
.arch-card p  { font-size: 11px; color: #57606a; margin: 0; }

/* ── Alert table ── */
.alert-row-CRITICAL { background: #fff0ef; }
.alert-row-WARNING  { background: #fffbe5; }
.alert-row-INFO     { background: #f0f8ff; }

/* ── Progress bar ── */
.lab-progress {
    background: #e0e4ea;
    border-radius: 4px;
    height: 8px;
    overflow: hidden;
    margin: 6px 0;
}
.lab-progress-fill {
    background: linear-gradient(90deg, #C74634, #9b2226);
    height: 100%;
    border-radius: 4px;
    transition: width 0.4s;
}

/* ── Tip box ── */
.tip-box {
    background: #f0f8ff;
    border: 1px solid #b6d4fe;
    border-radius: 8px;
    padding: 12px 14px;
    font-size: 13px;
    color: #0969da;
    margin: 10px 0;
}
.warn-box {
    background: #fffbe5;
    border: 1px solid #e3b341;
    border-radius: 8px;
    padding: 12px 14px;
    font-size: 13px;
    color: #9a6700;
    margin: 10px 0;
}
.success-box {
    background: #dafbe1;
    border: 1px solid #a3c9a8;
    border-radius: 8px;
    padding: 12px 14px;
    font-size: 13px;
    color: #1a7f37;
    margin: 10px 0;
}
</style>
""", unsafe_allow_html=True)

# ── Enhanced theme + animated architecture diagram ────────────────────────────
st.markdown("""
<style>
/* ===== Richer app backdrop ===== */
.stApp {
  background:
    radial-gradient(1200px 600px at 8% -12%, #eef2ff 0%, transparent 52%),
    radial-gradient(1000px 520px at 100% -6%, #fff1f0 0%, transparent 46%),
    #f4f6f9;
}

/* ===== Animated, glossy header banner ===== */
.oracle-header {
  background: linear-gradient(120deg,#C74634 0%,#9b2226 32%,#6e40c9 66%,#0969da 100%);
  background-size: 220% 220%;
  animation: hdrShift 14s ease infinite;
  box-shadow: 0 12px 32px rgba(110,64,201,.28);
  position: relative; overflow: hidden;
}
.oracle-header::after{
  content:''; position:absolute; top:0; left:-60%; width:38%; height:100%;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,.28), transparent);
  transform: skewX(-20deg); animation: hdrShine 7s ease-in-out infinite;
}
@keyframes hdrShift {0%{background-position:0% 50%;}50%{background-position:100% 50%;}100%{background-position:0% 50%;}}
@keyframes hdrShine {0%,100%{left:-60%;}55%{left:130%;}}

/* ===== Metric cards: gradient value text + hover lift ===== */
.metric-card{
  background: linear-gradient(180deg,#ffffff,#f7f9fc);
  box-shadow: 0 6px 18px rgba(26,26,46,.06);
  transition: transform .18s ease, box-shadow .18s ease;
}
.metric-card:hover{ transform: translateY(-4px); box-shadow:0 12px 26px rgba(26,26,46,.13); }
.metric-card .val{ background:linear-gradient(120deg,#C74634,#6e40c9);
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.metric-card.green .val{ background:linear-gradient(120deg,#1a7f37,#0891b2);
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.metric-card.blue .val{ background:linear-gradient(120deg,#0969da,#6e40c9);
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.metric-card.red .val{ background:linear-gradient(120deg,#C74634,#9b2226);
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.metric-card.orange .val{ background:linear-gradient(120deg,#bc4c00,#9a6700);
  -webkit-background-clip:text; background-clip:text; color:transparent; }

/* ===== Cards lift on hover ===== */
.cell-card, .arch-card, .fault-card{
  background: linear-gradient(180deg,#ffffff,#f7f9fc);
  transition: transform .15s ease, box-shadow .15s ease;
}
.cell-card:hover, .arch-card:hover, .fault-card:hover{
  transform: translateY(-3px); box-shadow:0 10px 22px rgba(26,26,46,.11);
}

/* ===== EXADATA ANIMATED ARCHITECTURE DIAGRAM ===== */
.exa-diagram{
  background: radial-gradient(900px 420px at 50% -25%, #232c54 0%, #161c3a 58%, #0e1224 100%);
  border:1px solid #2a3358; border-radius:18px; padding:20px 20px 26px;
  box-shadow: inset 0 0 70px rgba(0,0,0,.40), 0 16px 38px rgba(14,18,36,.35);
}
.exa-layer-label{
  color:#c3cbf0; font-size:11px; letter-spacing:2.5px; text-transform:uppercase;
  text-align:center; margin:8px 0 10px; font-weight:700;
}
.exa-row{ display:flex; gap:16px; justify-content:center; }
.exa-node{
  flex:1; border-radius:14px; padding:14px 12px; text-align:center;
  font-weight:700; font-size:14px; color:#eaf0ff; position:relative;
  border:1px solid rgba(255,255,255,.10);
  transition: all .45s cubic-bezier(.2,.8,.2,1);
}
.db-node{ background:linear-gradient(135deg,#1e3a8a,#2563eb); }
.cell-node{ background:linear-gradient(150deg,#3b1f5e,#5b2a9e);
  display:flex; flex-direction:column; gap:6px; }
.exa-sub{ display:block; font-size:10px; font-weight:500; opacity:.82; margin-top:3px; }
.cell-title{ font-size:14px; margin-bottom:3px; }
.cell-layer{
  font-size:10.5px; font-weight:600; padding:5px 6px; border-radius:7px;
  color:#f2f5ff;
  background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.16);
  transition: all .4s ease;
}
.cell-layer.flash{ background:rgba(255,193,7,.26); color:#fff6db; }
.cell-layer.hdd{ background:rgba(56,189,248,.22); color:#e6f6ff; }
.exa-fabric{
  margin:16px 0; height:46px; border-radius:12px; position:relative; overflow:hidden;
  display:flex; align-items:center; justify-content:center;
  color:#eafdff; font-weight:700; letter-spacing:1px; font-size:13px;
  background:linear-gradient(90deg,#0e7490,#0891b2,#06b6d4);
  border:1px solid rgba(255,255,255,.12);
  transition: all .45s ease;
}
.exa-dots{ position:absolute; inset:0; pointer-events:none; opacity:.75;
  background-image: radial-gradient(circle, rgba(255,255,255,.95) 2px, transparent 3px);
  background-size: 26px 100%; background-position:0 50%;
  animation: exaFlow 1s linear infinite;
}
.exa-dots.reverse{ animation-direction: reverse; }
@keyframes exaFlow{ from{background-position:0 50%;} to{background-position:26px 50%;} }
.exa-active{
  border-color:#ffd166 !important;
  box-shadow:0 0 0 2px rgba(255,209,102,.9), 0 0 26px rgba(255,209,102,.55);
  transform: translateY(-4px) scale(1.035); z-index:3;
  animation: exaPulse 1.5s ease-in-out infinite;
}
.cell-layer.exa-active{ transform:none; }
@keyframes exaPulse{
  0%,100%{ box-shadow:0 0 0 2px rgba(255,209,102,.85),0 0 18px rgba(255,209,102,.45);}
  50%{ box-shadow:0 0 0 3px rgba(255,209,102,1),0 0 34px rgba(255,209,102,.85);}
}
.exa-dim{ opacity:.6; filter:saturate(.7); }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE INIT
# ══════════════════════════════════════════════════════════════════════════════
def init_state():
    if "sim" not in st.session_state:
        st.session_state.sim = copy.deepcopy(DEFAULT_STATE)
    if "term_history" not in st.session_state:
        st.session_state.term_history = []   # list of {"tab","cmd","output","learn"}
    if "page" not in st.session_state:
        st.session_state.page = "🏠 Dashboard"
    if "lab_idx" not in st.session_state:
        st.session_state.lab_idx = 0         # which guided lab
    if "lab_step" not in st.session_state:
        st.session_state.lab_step = {}       # {lab_id: current_step_index}
    if "openai_key" not in st.session_state:
        st.session_state.openai_key = ""
    if "ai_model" not in st.session_state:
        st.session_state.ai_model = ai_client.DEFAULT_MODEL
    if "ai_stream" not in st.session_state:
        st.session_state.ai_stream = True
    if "ai_messages" not in st.session_state:
        st.session_state.ai_messages = [
            {"role": "assistant", "content": (
                "👋 Welcome to the **Exadata AI Coach**!\n\n"
                "I'm your expert DBA tutor. Ask me anything about:\n"
                "- Exadata architecture (Smart Scan, Flash Cache, IORM, CELLSRV)\n"
                "- CellCLI / DCLI commands and their outputs\n"
                "- ASM and Clusterware (GI) operations\n"
                "- Diagnosing performance issues\n"
                "- Interview prep questions\n\n"
                "Enter your OpenAI API key in the sidebar to get started. "
                "Your key is never stored — it lives only in your browser session."
            )}
        ]
    if "pending_cmd" not in st.session_state:
        st.session_state.pending_cmd = None
    if "pending_tab" not in st.session_state:
        st.session_state.pending_tab = "CellCLI"
    if "fault_log" not in st.session_state:
        st.session_state.fault_log = ["[INFO] Fault Lab ready — no active faults."]
    if "arch_tour_step" not in st.session_state:
        st.session_state.arch_tour_step = 0

init_state()
sim = st.session_state.sim

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;padding:10px 0 18px;">
      <div style="background:#C74634;color:white;font-weight:900;font-size:15px;
                  width:38px;height:38px;border-radius:8px;display:flex;
                  align-items:center;justify-content:center;">EX</div>
      <div>
        <div style="font-weight:700;font-size:15px;">Exadata Simulator</div>
        <div style="font-size:11px;color:#57606a;">Oracle DBA Lab</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Nav
    pages = [
        "🏠 Dashboard",
        "💻 Practice Terminal",
        "📚 Guided Labs",
        "🏗️ Architecture",
        "⚡ Fault Lab",
        "🤖 AI Coach",
    ]
    for p in pages:
        active = st.session_state.page == p
        if st.button(p, key=f"nav_{p}",
                     use_container_width=True,
                     type="primary" if active else "secondary"):
            st.session_state.page = p
            st.rerun()

    st.divider()

    # Cluster health
    offline = [c for c in sim["cells"] if c["status"] == "offline"]
    degraded = [c for c in sim["cells"] if c["status"] == "degraded"]
    active_faults = sim.get("faults", {})

    if offline:
        st.error(f"🔴 **Critical** — {len(offline)} cell(s) offline")
    elif degraded or active_faults:
        st.warning(f"🟡 **Degraded** — {len(active_faults)} fault(s) active")
    else:
        st.success("🟢 **Cluster Healthy**")

    # Progress tracker
    learned = st.session_state.sim.get("learned_commands", [])
    st.markdown(f"**Learning Progress**")
    pct = min(len(learned) / 20, 1.0)
    st.markdown(f"""
    <div class="lab-progress">
      <div class="lab-progress-fill" style="width:{int(pct*100)}%"></div>
    </div>
    <div style="font-size:11px;color:#57606a;">{len(learned)} commands tried · {int(pct*100)}% explored</div>
    """, unsafe_allow_html=True)

    st.divider()

    # OpenAI key + AI settings
    st.markdown("**🤖 AI Settings — OpenAI Key**")
    key_input = st.text_input(
        "API Key", value=st.session_state.openai_key,
        type="password", label_visibility="collapsed",
        placeholder="sk-... (powers every AI feature)"
    )
    if key_input != st.session_state.openai_key:
        st.session_state.openai_key = key_input
        if key_input.startswith("sk-"):
            st.success("✅ Key set")

    if ai_client.is_valid_key(st.session_state.openai_key):
        st.session_state.ai_model = st.selectbox(
            "Model", ai_client.AI_MODELS,
            index=ai_client.AI_MODELS.index(st.session_state.ai_model)
            if st.session_state.ai_model in ai_client.AI_MODELS else 0,
            help="gpt-4o-mini is fastest/cheapest; gpt-4o / gpt-4.1 give richer answers."
        )
        st.session_state.ai_stream = st.toggle(
            "Stream responses", value=st.session_state.ai_stream,
            help="Show AI answers token-by-token as they're generated."
        )
        if st.button("🔍 Test key", use_container_width=True):
            with st.spinner("Testing…"):
                ok, msg = ai_client.test_key(st.session_state.openai_key)
            (st.success if ok else st.error)(msg)

    st.divider()
    st.markdown("<div style='font-size:11px;color:#57606a;'>Exadata Simulator v1.0<br>Oracle DBA Learning Lab</div>",
                unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# HELPER: render learn panel content
# ══════════════════════════════════════════════════════════════════════════════
def render_learn_panel(learn: dict):
    if not learn:
        return
    st.markdown(f"### 📖 {learn['title']}")
    st.markdown(f"**🎯 Purpose**\n\n{learn['purpose']}")

    if learn.get("concepts"):
        st.markdown("**💡 Key Concepts**")
        for c in learn["concepts"]:
            st.markdown(f"- {c}")

    if learn.get("pitfalls"):
        st.markdown(
            f'<div class="warn-box">⚠️ <b>Common Pitfall</b><br>{learn["pitfalls"]}</div>',
            unsafe_allow_html=True
        )

    if learn.get("real_world"):
        with st.expander("🏭 Real-World Scenario", expanded=False):
            st.markdown(f"*{learn['real_world']}*")

    if learn.get("try_next"):
        st.markdown("**🎯 Try Next**")
        cols = st.columns(min(len(learn["try_next"]), 2))
        for i, cmd in enumerate(learn["try_next"]):
            tab_guess = (
                "ASMCMD" if cmd.lower() in ("lsdg","ls","du","lsdsk","lsct") or cmd.startswith("ls +")
                else "SRVCTL" if any(k in cmd.lower() for k in ("crsctl","srvctl","olsnodes"))
                else "SQL" if cmd.upper().startswith("SELECT")
                else "CellCLI"
            )
            with cols[i % 2]:
                if st.button(f"▶ {cmd}", key=f"try_{cmd}_{random.randint(0,99999)}",
                             use_container_width=True):
                    st.session_state.pending_cmd = cmd
                    st.session_state.pending_tab = tab_guess
                    st.session_state.page = "💻 Practice Terminal"
                    st.rerun()

    if learn.get("tags"):
        st.markdown(" ".join([
            f'<span class="learn-badge badge-beginner">{t}</span>'
            if t == "beginner" else
            f'<span class="learn-badge badge-intermediate">{t}</span>'
            if t == "intermediate" else
            f'<span class="learn-badge badge-advanced">{t}</span>'
            if t == "advanced" else
            f'<span class="learn-badge badge-health">{t}</span>'
            for t in learn["tags"]
        ]), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# AI HELPERS  (shared by every AI-powered feature)
# ══════════════════════════════════════════════════════════════════════════════
def ai_available() -> bool:
    return ai_client.is_valid_key(st.session_state.get("openai_key", ""))


# Signatures the static engine emits when it doesn't recognise a command.
_UNKNOWN_MARKERS = (
    "command not found", "unknown command", "asmcmd-08003",
    "sp2-0734", "unknown mode",
)

def looks_unknown(output: str) -> bool:
    low = (output or "").lower()
    return any(m in low for m in _UNKNOWN_MARKERS)


def render_ai(system: str, messages: list, *, temperature: float = 0.4,
              max_tokens: int = 900) -> str:
    """
    Render an AI response honouring the streaming toggle, and return the final
    text so the caller can persist it. Must be called inside the area where the
    answer should appear.
    """
    key = st.session_state.openai_key
    model = st.session_state.ai_model
    if st.session_state.ai_stream:
        gen = ai_client.ask_ai(key, system, messages, model=model,
                               stream=True, temperature=temperature,
                               max_tokens=max_tokens)
        return st.write_stream(gen)
    with st.spinner("🤖 Thinking…"):
        text = ai_client.ask_ai(key, system, messages, model=model,
                                stream=False, temperature=temperature,
                                max_tokens=max_tokens)
    st.markdown(text)
    return text


def _process_command(tab_name: str, raw_cmd: str):
    """
    Run a terminal command, update history + the learned-commands list.
    Used by both the input form and the auto-run of routed commands
    (Quick-start, Try-next, Labs, Faults, Architecture). Handles CLEAR.
    """
    cmd = (raw_cmd or "").strip()
    if not cmd:
        return
    out, learn = get_command_output(tab_name, cmd, sim)
    if out == "__CLEAR__":
        st.session_state.term_history = [
            h for h in st.session_state.term_history if h["tab"] != tab_name
        ]
        return
    st.session_state.term_history.append({
        "tab": tab_name, "cmd": cmd, "output": out, "learn": learn,
        "ts": datetime.now().strftime("%H:%M:%S"),
    })
    upper_cmd = cmd.upper()
    learned = st.session_state.sim.get("learned_commands", [])
    if upper_cmd not in learned:
        learned.append(upper_cmd)
        st.session_state.sim["learned_commands"] = learned


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
def page_dashboard():
    st.markdown("""
    <div class="oracle-header">
      <h1>⚡ Exadata Cluster Dashboard</h1>
      <p>EXACC-CLUSTER01 · 2 Database Nodes · 3 Storage Cells · InfiniBand 100Gb</p>
    </div>
    """, unsafe_allow_html=True)

    cells = sim["cells"]
    faults = sim.get("faults", {})
    online_cells = sum(1 for c in cells if c["status"] == "online")
    fc_hit = round(sum(c["flash_hit"] for c in cells) / 3)
    total_iops = sum(c["iops"] for c in cells)

    # ── KPI row ──────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    def kpi(col, label, val, sub, color="green"):
        with col:
            st.markdown(f"""
            <div class="metric-card {color}">
              <h3>{label}</h3>
              <div class="val">{val}</div>
              <div class="sub">{sub}</div>
            </div>""", unsafe_allow_html=True)

    kpi(c1, "DB Nodes",     "2 / 2",     "Both online",            "green")
    kpi(c2, "Storage Cells", f"{online_cells} / 3",
        "All healthy" if online_cells == 3 else f"{3-online_cells} offline!",
        "green" if online_cells == 3 else "red")
    kpi(c3, "Flash Cache Hit", f"{fc_hit}%",
        "Excellent (>85%)" if fc_hit > 85 else "Degraded!" ,
        "green" if fc_hit > 85 else "red")
    kpi(c4, "Total IOPS",   f"{total_iops//1000}K",  "~890K capacity",   "blue")
    kpi(c5, "Smart Scan",   "87%"  if "net_partition" not in faults else "41%",
        "Offload savings", "green" if "net_partition" not in faults else "orange")

    # ── Cell grid ─────────────────────────────────────────────────────────
    st.markdown("### 🖥️ Storage Cells")
    cols = st.columns(3)
    for i, c in enumerate(cells):
        with cols[i]:
            icon = "🟢" if c["status"] == "online" else ("🟠" if c["status"] == "degraded" else "🔴")
            st.markdown(f"""
            <div class="cell-card {c['status']}">
              <h4>{icon} {c['name']}</h4>
              <table>
                <tr><td>Status</td><td><b>{c['status'].upper()}</b></td></tr>
                <tr><td>CPU</td><td>{c['cpu']}%</td></tr>
                <tr><td>IOPS</td><td>{c['iops']//1000}K</td></tr>
                <tr><td>Flash Hit</td><td>{c['flash_hit']}%</td></tr>
                <tr><td>Temp</td><td>{c['temp']}°C</td></tr>
              </table>
            </div>""", unsafe_allow_html=True)

    # ── ASM quick view ────────────────────────────────────────────────────
    st.markdown("### 🗄️ ASM Diskgroups")
    asm_data = [
        {"name": "+DATA",    "used_pct": 72, "state": "MOUNTED", "free_tb": "53.8"},
        {"name": "+RECO",    "used_pct": 27, "state": "MOUNTED", "free_tb": "44.8"},
        {"name": "+DBFS_DG", "used_pct": 25, "state": "MOUNTED", "free_tb": "23.8"},
    ]
    for dg in asm_data:
        color = "red" if dg["used_pct"] > 85 else ("orange" if dg["used_pct"] > 70 else "green")
        c1, c2, c3 = st.columns([2, 4, 2])
        c1.markdown(f"**{dg['name']}**  \n<small>{dg['state']}</small>", unsafe_allow_html=True)
        c2.progress(dg["used_pct"] / 100)
        c3.markdown(f"`{dg['used_pct']}% used` · {dg['free_tb']} TB free")

    # ── Alerts ────────────────────────────────────────────────────────────
    st.markdown("### 🔔 Recent Alerts")
    alerts = sim.get("alerts", [])
    if not alerts:
        st.success("No active alerts.")
    else:
        cols = st.columns([1, 1, 2, 4, 1])
        cols[0].markdown("**Sev**"); cols[1].markdown("**Time**")
        cols[2].markdown("**Source**"); cols[3].markdown("**Message**"); cols[4].markdown("**Status**")
        st.divider()
        for a in alerts[:8]:
            cols = st.columns([1, 1, 2, 4, 1])
            sev_color = "🔴" if a["sev"] == "CRITICAL" else ("🟡" if a["sev"] == "WARNING" else "🔵")
            cols[0].markdown(f"{sev_color} {a['sev']}")
            cols[1].markdown(f"`{a['ts']}`")
            cols[2].write(a["src"])
            cols[3].write(a["msg"])
            cols[4].markdown("`Open`" if a.get("status", "Open") == "Open" else "~~Cleared~~")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: PRACTICE TERMINAL  (Do & Learn)
# ══════════════════════════════════════════════════════════════════════════════
def page_terminal():
    st.markdown("""
    <div class="oracle-header">
      <h1>💻 Practice Terminal — Do & Learn</h1>
      <p>Type commands and see simulated output alongside expert explanations.</p>
    </div>
    """, unsafe_allow_html=True)

    TABS = ["CellCLI", "SQL", "ASMCMD", "SRVCTL", "DCLI"]
    PROMPTS = {
        "CellCLI": "CellCLI> ",
        "SQL":     "SQL> ",
        "ASMCMD":  "ASMCMD> ",
        "SRVCTL":  "[grid@db01 ~]$ ",
        "DCLI":    "[oracle@db01 ~]$ dcli ",
    }
    PLACEHOLDERS = {
        "CellCLI": "LIST CELL   |   LIST PHYSICALDISK   |   HELP",
        "SQL":     "SELECT * FROM V$CELL   |   SELECT * FROM GV$ASM_DISK",
        "ASMCMD":  "lsdg   |   ls   |   du   |   lsdsk",
        "SRVCTL":  "crsctl stat res -t   |   srvctl status database -d ORCL   |   olsnodes",
        "DCLI":    "dcli -g cell_group hostname",
    }

    # If a routed command was just auto-run into a non-default tab, tell the user
    # which tab to look at (st.tabs always opens on the first tab).
    note = st.session_state.pop("autorun_note", None)
    if note and note[1] != TABS[0]:
        st.info(f"▶ Ran `{note[0]}` in the **{note[1]}** tab — "
                f"click the **{note[1]}** tab below to view the result.")

    selected_tab = st.tabs(TABS)

    for tab_idx, tab_obj in enumerate(selected_tab):
        tab_name = TABS[tab_idx]
        with tab_obj:
            # Auto-run a command routed to THIS tab (Quick-start, Try-next,
            # Labs, Faults, Architecture). This actually executes it instead of
            # just pre-filling the box, so a single click runs the command.
            pending = st.session_state.get("pending_cmd")
            pending_tab = st.session_state.get("pending_tab", "CellCLI")
            if pending and pending_tab == tab_name:
                _process_command(tab_name, pending)
                st.session_state.pending_cmd = None
                st.session_state.autorun_note = (pending, tab_name)
                st.rerun()

            # Command input form
            with st.form(key=f"form_{tab_name}", clear_on_submit=True):
                prompt_col, input_col, btn_col = st.columns([2, 7, 1])
                with prompt_col:
                    st.markdown(
                        f"<div style='padding-top:8px;font-family:monospace;font-size:13px;"
                        f"color:#C74634;font-weight:700;'>{PROMPTS[tab_name]}</div>",
                        unsafe_allow_html=True
                    )
                with input_col:
                    cmd_input = st.text_input(
                        "cmd",
                        placeholder=PLACEHOLDERS[tab_name],
                        label_visibility="collapsed"
                    )
                with btn_col:
                    submitted = st.form_submit_button("▶ Run", use_container_width=True, type="primary")

            if submitted and cmd_input.strip():
                _process_command(tab_name, cmd_input)
                st.rerun()

            # ── Display: output left, learn right ─────────────────────────
            tab_history = [h for h in st.session_state.term_history if h["tab"] == tab_name]

            if not tab_history:
                st.markdown(
                    f'<div class="tip-box">💡 <b>Get started:</b> Type a command above and click <b>▶ Run</b>. '
                    f'Try <code>HELP</code> to see all available commands for {tab_name}.</div>',
                    unsafe_allow_html=True
                )
                # Quickstart buttons
                quick_cmds = {
                    "CellCLI": ["LIST CELL", "LIST PHYSICALDISK", "LIST FLASHCACHE DETAIL", "LIST ALERTHISTORY"],
                    "SQL":     ["SELECT * FROM V$CELL", "SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'", "SELECT * FROM GV$ASM_DISK"],
                    "ASMCMD":  ["lsdg", "ls", "du", "lsdsk"],
                    "SRVCTL":  ["crsctl stat res -t", "srvctl status database -d ORCL", "olsnodes", "crsctl check crs"],
                    "DCLI":    ["dcli -g cell_group hostname", "dcli -g cell_group cellcli -e 'list cell'"],
                }
                st.markdown(f"**Quick start — click to run:**")
                btn_cols = st.columns(len(quick_cmds[tab_name]))
                for i, qcmd in enumerate(quick_cmds[tab_name]):
                    with btn_cols[i]:
                        if st.button(qcmd, key=f"qs_{tab_name}_{i}", use_container_width=True):
                            st.session_state.pending_cmd = qcmd
                            st.session_state.pending_tab = tab_name
                            st.rerun()

            else:
                # Show the latest entry prominently
                latest = tab_history[-1]
                left_col, right_col = st.columns([6, 4])

                with left_col:
                    st.markdown("**📟 Terminal Output**")
                    # Build terminal HTML
                    term_lines = ""
                    for h in tab_history[-10:]:  # last 10
                        term_lines += (
                            f'<div><span class="term-prompt">{PROMPTS[tab_name]}</span>'
                            f'<span class="term-cmd">{h["cmd"]}</span></div>'
                            f'<div class="term-output">{h["output"]}</div>'
                            f'<div style="height:8px"></div>'
                        )
                    st.markdown(
                        f'<div class="terminal-box">{term_lines}</div>',
                        unsafe_allow_html=True
                    )

                    # ── AI features on the latest output ──────────────────
                    if ai_available():
                        unknown = looks_unknown(latest["output"])
                        b1, b2 = st.columns(2)
                        with b1:
                            explain_click = st.button(
                                "🧠 Explain this output",
                                key=f"explain_{tab_name}", use_container_width=True
                            )
                        with b2:
                            sim_click = st.button(
                                "🤖 Simulate with AI",
                                key=f"aisim_{tab_name}", use_container_width=True,
                                disabled=not unknown,
                                help="The static engine didn't recognise this command — "
                                     "generate realistic output with AI."
                                     if unknown else
                                     "Only for commands the simulator doesn't already handle."
                            )

                        just_streamed = False
                        if explain_click:
                            st.markdown("**🧠 AI Explanation**")
                            msgs = ai_client.build_explain_messages(
                                tab_name, latest["cmd"], latest["output"], sim)
                            latest["ai_explain"] = render_ai(
                                ai_client.EXPLAIN_SYSTEM, msgs)
                            just_streamed = True
                        if latest.get("ai_explain") and not just_streamed:
                            st.markdown("**🧠 AI Explanation**")
                            st.markdown(latest["ai_explain"])

                        just_simmed = False
                        if sim_click and unknown:
                            st.markdown("**🤖 AI-Simulated Output** "
                                        "<span style='color:#9a6700;font-size:11px;'>"
                                        "(generated, not from the static engine)</span>",
                                        unsafe_allow_html=True)
                            msgs = ai_client.build_simulate_messages(
                                tab_name, latest["cmd"], sim)
                            latest["ai_sim"] = render_ai(
                                ai_client.SIMULATE_SYSTEM, msgs, temperature=0.2)
                            just_simmed = True
                        if latest.get("ai_sim") and not just_simmed:
                            st.markdown("**🤖 AI-Simulated Output** "
                                        "<span style='color:#9a6700;font-size:11px;'>"
                                        "(generated, not from the static engine)</span>",
                                        unsafe_allow_html=True)
                            st.code(latest["ai_sim"], language="text")
                    elif looks_unknown(latest["output"]):
                        st.markdown(
                            '<div class="tip-box">💡 This command isn\'t in the static '
                            'engine. Add your OpenAI key in the sidebar to <b>simulate '
                            'realistic output</b> and <b>explain</b> any command with AI.</div>',
                            unsafe_allow_html=True
                        )

                with right_col:
                    st.markdown("**📖 Learn Panel**")
                    if latest.get("learn"):
                        with st.container():
                            render_learn_panel(latest["learn"])
                    else:
                        st.markdown(
                            '<div class="tip-box">Run a command with documented learning content to see the explanation here.<br><br>'
                            'Try: <code>LIST CELL</code>, <code>LIST PHYSICALDISK</code>, <code>LIST FLASHCACHE DETAIL</code></div>',
                            unsafe_allow_html=True
                        )

                # ── History ───────────────────────────────────────────────
                if len(tab_history) > 1:
                    with st.expander(f"📜 Command History ({len(tab_history)} commands)", expanded=False):
                        for h in reversed(tab_history[:-1]):
                            st.markdown(f"`{h['ts']}` **{PROMPTS[tab_name]}{h['cmd']}**")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: GUIDED LABS
# ══════════════════════════════════════════════════════════════════════════════
def page_guided_labs():
    st.markdown("""
    <div class="oracle-header">
      <h1>📚 Guided Labs — Scenario Practice</h1>
      <p>Real-world scenarios with step-by-step guidance. Do each step in the Terminal, then mark it done.</p>
    </div>
    """, unsafe_allow_html=True)

    # Lab selector
    lab_names = [f"{l['icon']} {l['title']}" for l in GUIDED_LABS]
    selected_name = st.selectbox("Choose a Lab", lab_names, index=st.session_state.lab_idx)
    st.session_state.lab_idx = lab_names.index(selected_name)
    lab = GUIDED_LABS[st.session_state.lab_idx]

    # Lab header
    diff_color = {"Beginner": "🟢", "Intermediate": "🟡", "Advanced": "🔴"}
    c1, c2, c3 = st.columns([4, 1, 1])
    c1.markdown(f"### {lab['icon']} {lab['title']}")
    c2.markdown(f"**Level:** {diff_color.get(lab['difficulty'], '⚪')} {lab['difficulty']}")
    c3.markdown(f"**Duration:** ⏱ {lab['duration']}")

    st.info(f"**Scenario:** {lab['summary']}\n\n**Objective:** {lab['objective']}")

    lab_id = lab["id"]
    if lab_id not in st.session_state.lab_step:
        st.session_state.lab_step[lab_id] = 0

    current_step = st.session_state.lab_step[lab_id]
    total_steps = len(lab["steps"])

    # Progress bar
    pct = int((current_step / total_steps) * 100)
    st.markdown(f"""
    <div style="margin:12px 0 4px;font-size:13px;color:#57606a;">
      Progress: {current_step}/{total_steps} steps completed
    </div>
    <div class="lab-progress">
      <div class="lab-progress-fill" style="width:{pct}%"></div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # Steps
    for i, step in enumerate(lab["steps"]):
        done = i < current_step
        is_active = i == current_step

        status_icon = "✅" if done else ("▶️" if is_active else "⏸️")
        card_class = "lab-step done" if done else "lab-step"

        with st.expander(
            f"{status_icon} Step {step['step']}: {step['title']}",
            expanded=is_active
        ):
            st.markdown(f'<div class="scenario">📋 {step["scenario"]}</div>', unsafe_allow_html=True)

            left, right = st.columns([3, 2])
            with left:
                st.markdown(f"**📝 Your Task**\n\n{step['instruction']}")
                st.markdown(
                    f'<div class="tip-box">💡 <b>Hint:</b> {step["hint"]}<br>'
                    f'<small>Use the <b>{step["tab"]}</b> tab in the Practice Terminal.</small></div>',
                    unsafe_allow_html=True
                )

                # Quick-run button
                if st.button(
                    f"▶ Run `{step['command']}` in Terminal",
                    key=f"labrun_{lab_id}_{i}",
                    disabled=done
                ):
                    st.session_state.pending_cmd = step["command"]
                    st.session_state.pending_tab = step["tab"]
                    st.session_state.page = "💻 Practice Terminal"
                    st.rerun()

            with right:
                st.markdown(f'<div class="success-box">📖 <b>What You\'ll Learn</b><br><br>{step["what_you_learn"]}</div>',
                            unsafe_allow_html=True)
                st.markdown(
                    f'<div class="warn-box">✅ <b>Checkpoint</b><br>{step["checkpoint"]}</div>',
                    unsafe_allow_html=True
                )

            if is_active:
                if st.button(
                    "✅ Mark Step Complete → Next",
                    key=f"complete_{lab_id}_{i}",
                    type="primary"
                ):
                    st.session_state.lab_step[lab_id] = i + 1
                    st.rerun()

            if done:
                st.markdown('<div class="success-box">✅ Completed!</div>', unsafe_allow_html=True)

    if current_step >= total_steps:
        st.balloons()
        st.success(f"🎉 **Lab Complete!** You've finished *{lab['title']}*.\n\n"
                   "Move on to the next lab or revisit any step to reinforce the concepts.")
        if st.button("🔄 Reset This Lab", type="secondary"):
            st.session_state.lab_step[lab_id] = 0
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════════
ARCH_COMPONENTS = [
    {
        "key": "db_node",
        "icon": "🖥️", "name": "Database Node",
        "subtitle": "Compute + Oracle DB",
        "title": "Database Nodes — The Compute Layer",
        "body": """
**Role:** Database nodes run Oracle Database software (single instance or RAC). They are the compute layer — they execute SQL, manage memory (SGA/PGA), and coordinate with storage cells via InfiniBand for Smart Scan.

**Specs (X9M-2):** Up to 52 CPU cores, 1.5 TB RAM per node. Standard configs: 2 nodes (HA) up to 8 nodes (scale-out).

**Key services running here:**
- Oracle Database (SMON, PMON, DBWR, LGWR...)
- Oracle Clusterware (CRS, CSS, EVM)
- ASM instance

**Monitoring commands:**
```
srvctl status database -d ORCL   -- instance status
crsctl stat res -t                -- all resources
top / sar -u 1 5                  -- CPU utilization
```
        """,
    },
    {
        "key": "storage_cell",
        "icon": "📦", "name": "Storage Cell",
        "subtitle": "Storage + Smart Scan engine",
        "title": "Storage Cells — The Intelligent Storage Layer",
        "body": """
**Role:** Each storage cell is a full server (not just a disk shelf). It runs 3 critical daemons:

- **CELLSRV** — Cell Server. The brains. Handles all I/O requests from DB nodes. Executes Smart Scan predicate filtering, column projection, and bloom filters **before** data leaves the cell.
- **MS** — Management Server. Handles CellCLI connectivity and management commands.
- **RS** — Restart Server. Monitors CELLSRV and MS; automatically restarts them if they fail.

**Physical contents:** 12× HDD (10 TB each) + 4× NVMe Flash (3.2 TB each) = ~128 TB raw per cell.

**Key commands:**
```
LIST CELL DETAIL         -- full cell health
LIST PHYSICALDISK        -- disk hardware status
LIST ALERTHISTORY        -- event log
service cellsrv status   -- daemon status
```
        """,
    },
    {
        "key": "infiniband",
        "icon": "⚡", "name": "InfiniBand / RoCE",
        "subtitle": "100 Gb RDMA fabric",
        "title": "InfiniBand / RDMA Network — The High-Speed Backbone",
        "body": """
**Role:** The InfiniBand (or RoCE on X8M+) fabric connects DB nodes to storage cells at 100 Gb/s with ultra-low latency using RDMA (Remote Direct Memory Access).

**Why RDMA matters:** RDMA bypasses the OS kernel — data is written directly into application memory buffers. This enables:
- Sub-microsecond latency for reads from PMEM (X8M+)
- Near-local-memory access to Persistent Memory across the network
- High-throughput Smart Scan results delivery

**Bandwidth:** 100 Gb/s per port (each cell has 2 ports for redundancy).

**Diagnosing issues:**
```
dcli -g cell_group ibstat         -- InfiniBand port status
dcli -g cell_group ibping <ip>    -- connectivity test
LIST CELL DETAIL                  -- check interconnectCount
```
        """,
    },
    {
        "key": "smart_scan",
        "icon": "🔍", "name": "Smart Scan",
        "subtitle": "Cell-side query offload",
        "title": "Smart Scan — Exadata's Core Innovation",
        "body": """
**Role:** Smart Scan offloads filtering work from DB nodes to storage cells. Instead of sending ALL data over InfiniBand, the cell filters rows (predicate evaluation), projects columns, and applies bloom filters — returning only the rows and columns the query actually needs.

**Example savings:**
- Table: 1 TB
- Query filters: WHERE region='APAC' AND year=2023
- Smart Scan returns: 8 GB (99.2% savings!)

**Requirements for Smart Scan to fire:**
1. Full table scan or fast full index scan (not index range scan)
2. Table stored on Exadata grid disks
3. `CELL_OFFLOAD_PROCESSING = TRUE` (default)
4. Table not pinned in buffer cache (KEEP pool)

**Verify it's working:**
```sql
SELECT name, value FROM V$SYSSTAT
WHERE name IN (
  'cell physical IO bytes eligible for predicate offload',
  'cell physical IO bytes returned by smart scan'
);
-- savings = (eligible - returned) / eligible * 100%
```

**Smart Scan is NOT working if:** `eligible ≈ 0` for large table scans.
        """,
    },
    {
        "key": "flash_cache",
        "icon": "💨", "name": "Flash Cache",
        "subtitle": "NVMe hot data cache",
        "title": "Exadata Smart Flash Cache",
        "body": """
**Role:** NVMe flash storage on each cell caches frequently-accessed data blocks, dramatically reducing HDD latency (from ~10ms to ~0.1ms).

**Exadata Flash Cache Modes:**

| Mode | Description | Use Case |
|------|-------------|----------|
| **WriteThrough** | Writes go to disk immediately; flash only caches reads | Safer default |
| **WriteBack** | Writes absorbed by flash, destaged later | Higher performance, some risk |
| **Columnar** | Stores data in columnar format for Smart Scan | Analytics acceleration (X8M+) |

**Monitoring:**
```
LIST FLASHCACHE DETAIL    -- hitRatio, size, status per cell
```

**Key metric:** Hit ratio. Target >85%. If it drops to <50%, your working set doesn't fit in flash or a flash disk has failed.

**Cache pollution:** Large table scans can evict hot OLTP data. Mitigation: IORM with low_latency objective, or use `CELL_FLASH_CACHE=NONE` hint for batch queries.
        """,
    },
    {
        "key": "asm",
        "icon": "🗄️", "name": "ASM",
        "subtitle": "Automatic Storage Mgmt",
        "title": "ASM — Automatic Storage Management",
        "body": """
**Role:** Oracle's volume manager and filesystem for database files. ASM manages the Exadata GridDisks as ASM disks, organized into diskgroups with automatic striping and mirroring.

**Standard Exadata Diskgroups:**

| Diskgroup | Contents | Redundancy |
|-----------|----------|------------|
| +DATA | Datafiles, controlfiles, SPfile | NORMAL (2-way mirror) |
| +RECO | Archive logs, RMAN backups | NORMAL |
| +DBFS_DG | DBFS filesystem | NORMAL |

**Key ASMCMD commands:**
```
lsdg           -- diskgroup status and space
ls +DATA       -- browse DATA diskgroup
du +RECO       -- space usage in RECO
lsdsk          -- disk paths (maps to cells)
```

**Warning:** Usable_file_MB in `lsdg` is your REAL free space — it accounts for mirroring. With NORMAL redundancy, you have 50% of raw capacity. Alert at <15% usable.
        """,
    },
    {
        "key": "iorm",
        "icon": "⚖️", "name": "IORM",
        "subtitle": "I/O Resource Manager",
        "title": "IORM — I/O Resource Manager",
        "body": """
**Role:** IORM enforces I/O priorities at the STORAGE CELL level — not just at the database level. This is unique to Exadata and enables true workload isolation for multiple databases sharing the same hardware.

**Why it's special:** Regular Oracle Resource Manager (DBRM) controls CPU and parallel query — but if two databases share Exadata cells, both can consume all available I/O. IORM stops this at the hardware level.

**IORM Objectives:**

| Objective | Best For |
|-----------|----------|
| `auto` | Automatic calibration (default) |
| `low_latency` | OLTP workloads, minimize wait time |
| `high_throughput` | Batch/ETL, maximize data movement |
| `balanced` | Mixed OLTP + batch |

**Common Configuration:**
```
ALTER IORMPLAN
  dbPlan=((name=PRODDB,  share=8, level=1),
          (name=REPORTDB, share=3, level=2),
          (name=BATCHDB,  share=1, level=3))
  objective=auto;
```

**Check current plan:**
```
LIST IORMPLAN   -- in CellCLI
```
        """,
    },
    {
        "key": "clusterware",
        "icon": "🌐", "name": "Clusterware",
        "subtitle": "Grid Infrastructure",
        "title": "Oracle Clusterware (Grid Infrastructure)",
        "body": """
**Role:** Oracle Clusterware manages cluster membership, resource availability, and automatic failover for all Oracle stack components: databases, ASM, listeners, VIPs, and services.

**Core Daemons:**

| Daemon | Purpose |
|--------|---------|
| **OHASD** | Oracle High Availability Services Daemon — the root process, starts all others |
| **CRSD** | Manages resources (databases, ASM, VIPs). Handles failover. |
| **CSSD** | Node membership and split-brain protection. If CSSD dies → node reboots! |
| **EVMD** | Event management and notification |

**Essential commands:**
```
crsctl check crs           -- are daemons running?
crsctl stat res -t         -- all resource states
crsctl check cluster       -- cluster health
olsnodes -s                -- node membership status
```

**Split-brain protection:** CSSD uses voting disks in ASM to determine quorum. If a node loses connectivity and cannot determine quorum, it **reboots itself** (STONITH — Shoot The Other Node In The Head). This is by design — a split-brain (both nodes thinking they are master) is far more dangerous than a reboot.
        """,
    },
]

# ── Animated diagram: builds the HTML for one tour frame ──────────────────────
_CELL_CHILDREN = {
    "cell0": ["srv0", "flash0", "hdd0"],
    "cell1": ["srv1", "flash1", "hdd1"],
    "cell2": ["srv2", "flash2", "hdd2"],
}

def _exa_diagram_html(active, flow=""):
    A = set(active)
    focus = bool(A)

    def top_cls(node_id, base):
        related = {node_id, *_CELL_CHILDREN.get(node_id, [])}
        if node_id in A:
            return f"{base} exa-active"
        if focus and related.isdisjoint(A):
            return f"{base} exa-dim"
        return base

    def leaf_cls(leaf_id, base):
        return f"{base} exa-active" if leaf_id in A else base

    if "fabric" in A:
        fabric = "exa-fabric exa-active"
    elif focus and not flow:
        fabric = "exa-fabric exa-dim"
    else:
        fabric = "exa-fabric"

    cells_html = ""
    for cid, sid, fid, hid, label in [
        ("cell0", "srv0", "flash0", "hdd0", "CELL01"),
        ("cell1", "srv1", "flash1", "hdd1", "CELL02"),
        ("cell2", "srv2", "flash2", "hdd2", "CELL03"),
    ]:
        cells_html += (
            f'<div class="{top_cls(cid, "exa-node cell-node")}">'
            f'  <div class="cell-title">📦 {label}</div>'
            f'  <div class="{leaf_cls(sid, "cell-layer srv")}">CELLSRV · Smart Scan</div>'
            f'  <div class="{leaf_cls(fid, "cell-layer flash")}">⚡ Flash Cache</div>'
            f'  <div class="{leaf_cls(hid, "cell-layer hdd")}">🗄️ GridDisks (HDD)</div>'
            f'</div>'
        )

    dots = ""
    if flow == "ib":
        dots = '<div class="exa-dots"></div>'
    elif flow == "smartscan":
        dots = '<div class="exa-dots reverse"></div>'

    return (
        '<div class="exa-diagram">'
        '  <div class="exa-layer-label">Compute Layer · Oracle RAC + Grid Infrastructure</div>'
        '  <div class="exa-row">'
        f'    <div class="{top_cls("db01", "exa-node db-node")}">🖥️ db01<span class="exa-sub">Oracle DB · ASM · CRS</span></div>'
        f'    <div class="{top_cls("db02", "exa-node db-node")}">🖥️ db02<span class="exa-sub">Oracle DB · ASM · CRS</span></div>'
        '  </div>'
        f'  <div class="{fabric}">⚡ InfiniBand / RoCE — 100 Gb RDMA Fabric{dots}</div>'
        '  <div class="exa-layer-label">Intelligent Storage Layer</div>'
        f'  <div class="exa-row">{cells_html}</div>'
        '</div>'
    )


# ── The step-by-step narrative for the guided tour ────────────────────────────
ARCH_TOUR = [
    {"key": "db_node", "icon": "🖥️", "title": "Database (Compute) Nodes",
     "active": ["db01", "db02"], "flow": "",
     "caption": ("This is where <b>Oracle Database</b> actually runs — SQL execution, the "
                 "SGA/PGA memory, and Oracle Clusterware. Our cluster has two nodes, "
                 "<b>db01</b> and <b>db02</b>, forming a 2-node <b>RAC</b> for high availability. "
                 "Crucially, the DB nodes hold <b>no data themselves</b> — every block lives on "
                 "the storage cells below.")},
    {"key": "storage_cell", "icon": "📦", "title": "Storage Cells",
     "active": ["cell0", "cell1", "cell2"], "flow": "",
     "caption": ("Each <b>storage cell</b> is a full server, not just a disk shelf. It runs "
                 "<b>CELLSRV</b> (all I/O + Smart Scan), <b>MS</b> (management) and <b>RS</b> "
                 "(restart). Three cells give you capacity <i>and</i> the parallelism that makes "
                 "Exadata fast — every query is served by all cells at once.")},
    {"key": "infiniband", "icon": "⚡", "title": "InfiniBand / RoCE Fabric",
     "active": ["fabric"], "flow": "ib",
     "caption": ("Cells and DB nodes talk over a <b>100 Gb InfiniBand / RoCE</b> fabric using "
                 "<b>RDMA</b> — data lands directly in memory, bypassing the OS kernel. Watch the "
                 "packets streaming across: this ultra-low-latency backbone is what lets remote "
                 "storage feel almost local.")},
    {"key": "smart_scan", "icon": "🔍", "title": "Smart Scan — Query Offload",
     "active": ["srv0", "srv1", "srv2", "fabric", "db01", "db02"], "flow": "smartscan",
     "caption": ("Exadata's superpower. Instead of shipping whole tables up, <b>CELLSRV filters "
                 "rows and columns inside each cell</b> and returns only what the query needs. A "
                 "1 TB scan can come back as a few GB — notice the trimmed data flowing <i>up</i> "
                 "from the cells to compute.")},
    {"key": "flash_cache", "icon": "💨", "title": "Smart Flash Cache",
     "active": ["flash0", "flash1", "flash2"], "flow": "",
     "caption": ("Each cell has <b>NVMe Flash Cache</b> that keeps hot blocks in flash instead of "
                 "spinning disk — dropping read latency from ~10 ms to ~0.1 ms. A healthy hit "
                 "ratio is <b>&gt;85%</b>. That's the layer glowing inside every cell now.")},
    {"key": "asm", "icon": "🗄️", "title": "ASM — Storage Management",
     "active": ["hdd0", "hdd1", "hdd2"], "flow": "",
     "caption": ("Below flash sit the <b>GridDisks on HDD</b>, which <b>ASM</b> stripes and "
                 "mirrors into diskgroups (+DATA, +RECO). With <b>NORMAL redundancy</b> your "
                 "usable space is half the raw — and a failed disk triggers an automatic ASM "
                 "rebalance from the mirror copies.")},
    {"key": "iorm", "icon": "⚖️", "title": "IORM — I/O Resource Manager",
     "active": ["srv0", "srv1", "srv2", "fabric"], "flow": "ib",
     "caption": ("When multiple databases share these cells, <b>IORM</b> enforces I/O priorities "
                 "<b>at the storage level</b> — something only Exadata can do. It decides whose "
                 "I/O crosses the fabric first, protecting OLTP from heavy batch jobs.")},
    {"key": "clusterware", "icon": "🌐", "title": "Clusterware (Grid Infrastructure)",
     "active": ["db01", "db02"], "flow": "",
     "caption": ("Tying it together, <b>Oracle Clusterware</b> on the DB nodes manages "
                 "membership, failover and every resource (DB, ASM, VIPs, listeners). If a node "
                 "loses quorum it reboots itself (<b>STONITH</b>) to prevent split-brain — keeping "
                 "the cluster consistent.")},
]

# Map a tour component to a runnable command in the Practice Terminal.
_ARCH_CMD_MAP = {
    "db_node":      ("srvctl status database -d ORCL", "SRVCTL"),
    "storage_cell": ("LIST CELL DETAIL", "CellCLI"),
    "infiniband":   ("LIST CELL DETAIL", "CellCLI"),
    "smart_scan":   ("SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'", "SQL"),
    "flash_cache":  ("LIST FLASHCACHE DETAIL", "CellCLI"),
    "asm":          ("lsdg", "ASMCMD"),
    "iorm":         ("LIST IORMPLAN", "CellCLI"),
    "clusterware":  ("crsctl stat res -t", "SRVCTL"),
}


def _arch_guided_tour():
    step = max(0, min(st.session_state.arch_tour_step, len(ARCH_TOUR) - 1))
    st.session_state.arch_tour_step = step
    t = ARCH_TOUR[step]

    # Animated diagram for this frame
    st.markdown(_exa_diagram_html(t["active"], t.get("flow", "")), unsafe_allow_html=True)

    # Progress
    pct = int((step + 1) / len(ARCH_TOUR) * 100)
    st.markdown(
        f'<div style="margin:14px 0 4px;font-size:13px;color:#57606a;">'
        f'Step {step + 1} of {len(ARCH_TOUR)} · {t["icon"]} {t["title"]}</div>'
        f'<div class="lab-progress"><div class="lab-progress-fill" style="width:{pct}%"></div></div>',
        unsafe_allow_html=True,
    )

    # Caption card
    st.markdown(
        f'<div class="learn-panel" style="margin-top:12px;">'
        f'<h3>{t["icon"]} {t["title"]}</h3>'
        f'<div style="font-size:14px;color:#1a1a2e;line-height:1.65;">{t["caption"]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Navigation
    nav = st.columns([1.2, 1.6, 1.2])
    with nav[0]:
        if st.button("⏮ Previous", disabled=step == 0, use_container_width=True):
            st.session_state.arch_tour_step = step - 1
            st.rerun()
    with nav[2]:
        if step < len(ARCH_TOUR) - 1:
            if st.button("Next ⏭", type="primary", use_container_width=True):
                st.session_state.arch_tour_step = step + 1
                st.rerun()
        else:
            if st.button("🔄 Restart Tour", type="primary", use_container_width=True):
                st.session_state.arch_tour_step = 0
                st.rerun()

    # Full detail + actions
    comp = next((c for c in ARCH_COMPONENTS if c["key"] == t["key"]), None)
    if comp:
        with st.expander(f"📖 Full detail — {comp['title']}", expanded=False):
            st.markdown(comp["body"])

        a1, a2 = st.columns(2)
        with a1:
            if st.button("▶ Try related command in Terminal",
                         key=f"tourcmd_{t['key']}", use_container_width=True):
                cc, tt = _ARCH_CMD_MAP.get(t["key"], ("LIST CELL", "CellCLI"))
                st.session_state.pending_cmd = cc
                st.session_state.pending_tab = tt
                st.session_state.page = "💻 Practice Terminal"
                st.rerun()
        analog_click = False
        with a2:
            if ai_available():
                analog_click = st.button("🧠 Explain with an analogy (AI)",
                                         key=f"touranalog_{t['key']}",
                                         use_container_width=True)

        txt_key = f"_tour_ai_{t['key']}"
        just = False
        if analog_click:
            st.markdown("**🧠 AI Analogy**")
            msgs = [{"role": "user", "content": (
                f"Explain the Exadata component '{comp['title']}' to a beginner using ONE vivid "
                "real-world analogy, then 2-3 short bullets on why it matters. Under 150 words.")}]
            st.session_state[txt_key] = render_ai(
                "You are an expert Exadata instructor who teaches with memorable analogies.",
                msgs, temperature=0.6, max_tokens=350)
            just = True
        if st.session_state.get(txt_key) and not just:
            st.markdown("**🧠 AI Analogy**")
            st.markdown(st.session_state[txt_key])


def page_architecture():
    st.markdown("""
    <div class="oracle-header">
      <h1>🏗️ Architecture Explorer</h1>
      <p>Take the animated guided tour, or click any component to dive deep.</p>
    </div>
    """, unsafe_allow_html=True)

    mode = st.radio("View", ["🎬 Guided Tour", "🔍 Explore Components"],
                    horizontal=True, label_visibility="collapsed")
    if mode == "🎬 Guided Tour":
        _arch_guided_tour()
        return

    if "arch_selected" not in st.session_state:
        st.session_state.arch_selected = None

    # Component grid
    cols_per_row = 4
    for row_start in range(0, len(ARCH_COMPONENTS), cols_per_row):
        row = ARCH_COMPONENTS[row_start : row_start + cols_per_row]
        cols = st.columns(cols_per_row)
        for i, comp in enumerate(row):
            with cols[i]:
                selected = st.session_state.arch_selected == comp["key"]
                border = "2px solid #C74634" if selected else "1px solid #e0e4ea"
                bg = "#fff8f7" if selected else "white"
                st.markdown(f"""
                <div class="arch-card" style="border:{border};background:{bg};">
                  <div class="arch-icon">{comp['icon']}</div>
                  <h4>{comp['name']}</h4>
                  <p>{comp['subtitle']}</p>
                </div>""", unsafe_allow_html=True)
                if st.button(f"Explore {comp['name']}", key=f"arch_{comp['key']}",
                             use_container_width=True,
                             type="primary" if selected else "secondary"):
                    st.session_state.arch_selected = comp["key"]
                    st.rerun()

    # Detail panel
    if st.session_state.arch_selected:
        comp = next((c for c in ARCH_COMPONENTS if c["key"] == st.session_state.arch_selected), None)
        if comp:
            st.divider()
            st.markdown(f"## {comp['icon']} {comp['title']}")
            st.markdown(comp["body"])
            st.divider()
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("▶ Try related commands in Terminal", type="primary"):
                    cmd_map = {
                        "db_node":      ("srvctl status database -d ORCL", "SRVCTL"),
                        "storage_cell": ("LIST CELL DETAIL", "CellCLI"),
                        "infiniband":   ("LIST CELL DETAIL", "CellCLI"),
                        "smart_scan":   ("SELECT * FROM V$SYSSTAT WHERE name LIKE 'cell%'", "SQL"),
                        "flash_cache":  ("LIST FLASHCACHE DETAIL", "CellCLI"),
                        "asm":          ("lsdg", "ASMCMD"),
                        "iorm":         ("LIST IORMPLAN", "CellCLI"),
                        "clusterware":  ("crsctl stat res -t", "SRVCTL"),
                    }
                    c, t = cmd_map.get(comp["key"], ("LIST CELL", "CellCLI"))
                    st.session_state.pending_cmd = c
                    st.session_state.pending_tab = t
                    st.session_state.page = "💻 Practice Terminal"
                    st.rerun()
    else:
        st.markdown(
            '<div class="tip-box" style="margin-top:20px;">👆 Click <b>Explore</b> on any component above to see a detailed explanation.</div>',
            unsafe_allow_html=True
        )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: FAULT LAB
# ══════════════════════════════════════════════════════════════════════════════
def page_fault_lab():
    st.markdown("""
    <div class="oracle-header">
      <h1>⚡ Fault Injection Lab</h1>
      <p>Inject real production faults, then diagnose them using the Terminal. Learn by doing.</p>
    </div>
    """, unsafe_allow_html=True)

    faults = sim.get("faults", {})

    # Active fault banner
    if faults:
        fault_names = [f["name"] for f in FAULT_DEFS if f["id"] in faults]
        st.error(f"🚨 **Active Faults:** {', '.join(fault_names)}\n\nGo to the Practice Terminal to diagnose!")
    else:
        st.success("✅ No active faults — system healthy. Inject a fault below to practice.")

    st.divider()

    # Fault cards — 2 columns
    left_col, right_col = st.columns(2)
    for i, fault in enumerate(FAULT_DEFS):
        col = left_col if i % 2 == 0 else right_col
        is_active = fault["id"] in faults

        with col:
            card_class = "fault-card active" if is_active else "fault-card"
            sev_class = f"fault-sev-{fault['severity']}"
            icon = fault["icon"]
            sev = fault["severity"]

            st.markdown(f"""
            <div class="{card_class}">
              <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">
                <span style="font-size:20px">{icon}</span>
                <b>{fault['name']}</b>
                <span class="{sev_class}" style="margin-left:auto;">{sev}</span>
              </div>
              <p style="font-size:13px;color:#57606a;margin-bottom:10px;">{fault['desc']}</p>
            </div>""", unsafe_allow_html=True)

            if is_active:
                # Show diagnosis guidance
                with st.expander("🔍 Diagnosis Guide", expanded=True):
                    st.markdown("**Symptoms to expect:**")
                    for s in fault["symptoms"]:
                        st.markdown(f"- {s}")
                    st.markdown("**Commands to run (in Terminal):**")
                    for cmd in fault["diagnosis"]:
                        tab_g = ("ASMCMD" if cmd.lower() in ("lsdg","du","lsdsk")
                                 else "SQL" if cmd.upper().startswith("SELECT")
                                 else "SRVCTL" if any(k in cmd.lower() for k in ("crsctl","srvctl","olsnodes"))
                                 else "CellCLI")
                        if st.button(f"▶ {cmd}", key=f"diag_{fault['id']}_{cmd}"):
                            st.session_state.pending_cmd = cmd
                            st.session_state.pending_tab = tab_g
                            st.session_state.page = "💻 Practice Terminal"
                            st.rerun()
                    st.markdown(f"**Remediation:**\n\n*{fault['remediation']}*")

                if st.button(f"🩹 Heal — {fault['name']}", key=f"heal_{fault['id']}",
                             use_container_width=True):
                    _heal_fault(fault["id"])
                    st.rerun()
            else:
                if st.button(f"⚡ Inject — {fault['name']}", key=f"inject_{fault['id']}",
                             type="primary", use_container_width=True):
                    _inject_fault(fault["id"])
                    st.rerun()

    # Event log
    st.divider()
    st.markdown("### 📋 Fault Event Log")
    log_container = st.container()
    with log_container:
        log_text = "\n".join(st.session_state.fault_log[-30:])
        st.code(log_text, language="text")


def _ts():
    return datetime.now().strftime("%H:%M:%S")

def _inject_fault(fault_id):
    sim["faults"][fault_id] = True
    fault = next(f for f in FAULT_DEFS if f["id"] == fault_id)
    st.session_state.fault_log.append(f"[{_ts()}] FAULT INJECTED: {fault['name']}")

    if fault_id == "cell_offline":
        sim["cells"][1]["status"] = "offline"
        sim["alerts"].insert(0, {"sev": "CRITICAL", "ts": _ts(), "src": "CELL02",
                                  "comp": "Storage Cell", "msg": "CELL02 offline — CELLSRV stopped",
                                  "status": "Open"})
        st.session_state.fault_log.append(f"[{_ts()}] CELL02: cellsrv stopped. Cell unreachable.")
        st.session_state.fault_log.append(f"[{_ts()}] HINT: Run 'LIST CELL' in CellCLI → check Dashboard")

    elif fault_id == "disk_failure":
        sim["cells"][0]["status"] = "degraded"
        sim["alerts"].insert(0, {"sev": "CRITICAL", "ts": _ts(), "src": "CELL01",
                                  "comp": "Physical Disk", "msg": "PD_01 failed — ASM rebalance started",
                                  "status": "Open"})
        st.session_state.fault_log.append(f"[{_ts()}] CELL01: PD_01 → failed. CD_01_CELL01 → failed.")
        st.session_state.fault_log.append(f"[{_ts()}] ASM: Rebalance started on +DATA (power=4).")
        st.session_state.fault_log.append(f"[{_ts()}] HINT: LIST PHYSICALDISK → LIST CELLDISK → GV$ASM_OPERATION")

    elif fault_id == "flash_cache":
        for c in sim["cells"]:
            c["flash_hit"] = random.randint(10, 14)
        sim["alerts"].insert(0, {"sev": "WARNING", "ts": _ts(), "src": "ALL",
                                  "comp": "Flash Cache", "msg": "Flash cache hit ratio < 15%",
                                  "status": "Open"})
        st.session_state.fault_log.append(f"[{_ts()}] Flash Cache: hit ratio dropped → ~12%. I/O spike.")
        st.session_state.fault_log.append(f"[{_ts()}] HINT: LIST FLASHCACHE DETAIL → V$SYSSTAT cell stats")

    elif fault_id == "high_cpu":
        for c in sim["cells"]:
            c["cpu"] = random.randint(93, 98)
        sim["alerts"].insert(0, {"sev": "CRITICAL", "ts": _ts(), "src": "DB01/DB02",
                                  "comp": "CPU", "msg": "DB node CPU at 95%+",
                                  "status": "Open"})
        st.session_state.fault_log.append(f"[{_ts()}] DB01: CPU 97%. DB02: CPU 95%.")
        st.session_state.fault_log.append(f"[{_ts()}] HINT: SELECT sid,username,event FROM V$SESSION WHERE status='ACTIVE'")

    elif fault_id == "asm_rebalance":
        sim["alerts"].insert(0, {"sev": "WARNING", "ts": _ts(), "src": "ASM",
                                  "comp": "+DATA", "msg": "ASM rebalance at power=11 — high I/O",
                                  "status": "Open"})
        st.session_state.fault_log.append(f"[{_ts()}] ASM: Rebalance power=11. I/O contention.")
        st.session_state.fault_log.append(f"[{_ts()}] HINT: SELECT * FROM GV$ASM_OPERATION; ALTER DISKGROUP DATA REBALANCE POWER 1;")

    elif fault_id == "net_partition":
        sim["cells"][2]["status"] = "degraded"
        sim["alerts"].insert(0, {"sev": "CRITICAL", "ts": _ts(), "src": "CELL03",
                                  "comp": "InfiniBand", "msg": "IB link degraded — Smart Scan partial loss",
                                  "status": "Open"})
        st.session_state.fault_log.append(f"[{_ts()}] InfiniBand: CELL03 link degraded. Smart Scan 87%→41%.")
        st.session_state.fault_log.append(f"[{_ts()}] HINT: LIST CELL DETAIL → V$SYSSTAT cell stats")


def _heal_fault(fault_id):
    if fault_id in sim["faults"]:
        del sim["faults"][fault_id]
    fault = next(f for f in FAULT_DEFS if f["id"] == fault_id)
    st.session_state.fault_log.append(f"[{_ts()}] HEALED: {fault['name']}")

    if fault_id == "cell_offline":
        sim["cells"][1]["status"] = "online"
    elif fault_id == "disk_failure":
        sim["cells"][0]["status"] = "online"
    elif fault_id == "flash_cache":
        for c in sim["cells"]:
            c["flash_hit"] = random.randint(93, 97)
    elif fault_id == "high_cpu":
        for c in sim["cells"]:
            c["cpu"] = random.randint(18, 34)
    elif fault_id == "net_partition":
        sim["cells"][2]["status"] = "online"

    # Clear open alerts
    for a in sim["alerts"]:
        a["status"] = "Cleared"
    st.session_state.fault_log.append(f"[{_ts()}] System restored to healthy state.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: AI COACH
# ══════════════════════════════════════════════════════════════════════════════
def page_ai_coach():
    st.markdown("""
    <div class="oracle-header">
      <h1>🤖 AI Exadata Coach</h1>
      <p>Your expert DBA tutor — ask anything about Exadata architecture, commands, performance, and interview prep.</p>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.openai_key.startswith("sk-"):
        st.warning(
            "⚠️ **OpenAI API key required.** Enter your key in the sidebar (`sk-...`) to activate the AI Coach.\n\n"
            "Your key is used only for this session and never stored."
        )

    # Quick prompts
    st.markdown("**Quick Questions:**")
    quick_prompts = [
        "Explain Smart Scan in simple terms",
        "What is CELLSRV and what does it do?",
        "How does Flash Cache work?",
        "Explain IORM and how to configure it",
        "Give me 5 common Exadata interview questions",
        "What is the difference between Exadata X8M and X9M?",
        "How do I diagnose a Smart Scan that is not working?",
        "What happens when a physical disk fails on Exadata?",
    ]
    q_cols = st.columns(4)
    for i, qp in enumerate(quick_prompts):
        with q_cols[i % 4]:
            if st.button(qp, key=f"qp_{i}", use_container_width=True):
                st.session_state.ai_messages.append({"role": "user", "content": qp})
                if st.session_state.openai_key.startswith("sk-"):
                    _call_openai(qp)
                else:
                    st.session_state.ai_messages.append({
                        "role": "assistant",
                        "content": "⚠️ Please enter your OpenAI API key in the sidebar first."
                    })
                st.rerun()

    st.divider()

    # Chat history
    for msg in st.session_state.ai_messages:
        with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "👤"):
            st.markdown(msg["content"])

    # Input
    user_input = st.chat_input("Ask anything about Exadata...")
    if user_input:
        st.session_state.ai_messages.append({"role": "user", "content": user_input})
        if st.session_state.openai_key.startswith("sk-"):
            _call_openai(user_input)
        else:
            st.session_state.ai_messages.append({
                "role": "assistant",
                "content": "⚠️ Please enter your OpenAI API key in the sidebar to get AI responses."
            })
        st.rerun()


def _call_openai(user_message: str):
    """Call OpenAI (via the central ai_client) and append the reply to ai_messages."""
    system_prompt = (
        "You are an expert Oracle Exadata DBA tutor inside an interactive Exadata "
        "Simulator. Your role: teach DBAs about Exadata architecture, administration, "
        "performance tuning, and troubleshooting.\n\n"
        f"Current simulator state:\n{ai_client.sim_state_summary(sim)}\n\n"
        "Instructions:\n"
        "- Be concise but thorough. Use code blocks for commands.\n"
        "- Reference simulator commands when relevant (CellCLI, SQL, ASMCMD, SRVCTL, DCLI tabs).\n"
        "- If there are active faults, reference them in your answer when useful.\n"
        "- For interview questions, give model answers a senior DBA would give.\n"
        "- Format with markdown: bold key terms, use code blocks for commands."
    )
    # Last 10 turns of conversation (without the system message).
    convo = [{"role": m["role"], "content": m["content"]}
             for m in st.session_state.ai_messages[-10:]]

    with st.spinner("🤖 Thinking..."):
        reply = ai_client.ask_ai(
            st.session_state.openai_key, system_prompt, convo,
            model=st.session_state.ai_model, stream=False,
            temperature=0.7, max_tokens=900,
        )
    st.session_state.ai_messages.append({"role": "assistant", "content": reply})


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════
page = st.session_state.page

if   page == "🏠 Dashboard":         page_dashboard()
elif page == "💻 Practice Terminal":  page_terminal()
elif page == "📚 Guided Labs":        page_guided_labs()
elif page == "🏗️ Architecture":       page_architecture()
elif page == "⚡ Fault Lab":          page_fault_lab()
elif page == "🤖 AI Coach":           page_ai_coach()
