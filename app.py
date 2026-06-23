"""
Krishi Bondhu – Streamlit Front-End (app.py)
Talks to the agent layer via a thin async wrapper so the ADK pipeline
(orchestrator → diagnosis_agent / advisory_agent → MCP tools) runs inside
the same process.  Guardrails are applied before the query ever reaches ADK.
"""

import asyncio
import os
import sys
import time
from typing import Generator

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="কৃষি বন্ধু | Krishi Bondhu",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Hind+Siliguri:wght@300;400;500;600&display=swap');

/* ─── Root colour tokens ─── */
:root {
  --green-900: #064e3b;
  --green-800: #065f46;
  --green-700: #047857;
  --green-500: #10b981;
  --green-400: #34d399;
  --green-100: #d1fae5;
  --amber-500: #f59e0b;
  --amber-100: #fef3c7;
  --red-500:   #ef4444;
  --red-100:   #fee2e2;
  --blue-500:  #3b82f6;
  --blue-100:  #dbeafe;
  --grey-50:   #f9fafb;
  --grey-100:  #f3f4f6;
  --grey-200:  #e5e7eb;
  --grey-600:  #4b5563;
  --grey-800:  #1f2937;
  --grey-900:  #111827;
  --card-bg:   rgba(255,255,255,0.85);
  --card-border: rgba(16,185,129,0.2);
}

/* ─── Global reset ─── */
html, body, [class*="css"] {
  font-family: 'Inter', 'Hind Siliguri', sans-serif;
  background: linear-gradient(135deg, #ecfdf5 0%, #f0fdf4 50%, #fafff7 100%);
}

/* ─── Hide Streamlit chrome ─── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

/* ─── Hero banner ─── */
.hero {
  background: linear-gradient(135deg, var(--green-800) 0%, var(--green-700) 60%, var(--green-500) 100%);
  border-radius: 20px;
  padding: 2.2rem 2.5rem;
  margin-bottom: 1.8rem;
  color: white;
  box-shadow: 0 8px 32px rgba(4,120,87,0.25);
  position: relative;
  overflow: hidden;
}
.hero::before {
  content: '';
  position: absolute; top: -50%; right: -10%;
  width: 400px; height: 400px;
  background: radial-gradient(circle, rgba(255,255,255,0.06) 0%, transparent 70%);
  border-radius: 50%;
}
.hero-title {
  font-size: 2.4rem; font-weight: 700;
  margin: 0; line-height: 1.15;
  text-shadow: 0 2px 8px rgba(0,0,0,0.18);
}
.hero-sub  { font-size: 1.05rem; opacity: 0.88; margin-top: 0.4rem; font-weight: 300; }
.hero-badge {
  display: inline-flex; align-items: center; gap: 6px;
  background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.3);
  padding: 4px 12px; border-radius: 20px; font-size: 0.78rem;
  margin-top: 0.9rem; backdrop-filter: blur(6px);
}

/* ─── Sidebar ─── */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, var(--green-900) 0%, #0a4030 100%) !important;
  color: white;
}
[data-testid="stSidebar"] * { color: white !important; }
[data-testid="stSidebar"] .sidebar-section {
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.12);
  border-radius: 12px;
  padding: 1rem;
  margin-bottom: 1rem;
}
[data-testid="stSidebar"] h3 { font-size: 0.85rem; letter-spacing: 0.08em; opacity: 0.7; text-transform: uppercase; }

/* ─── Pill chips ─── */
.chip {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 999px; font-size: 0.75rem;
  font-weight: 500; white-space: nowrap;
}
.chip-green { background: var(--green-100); color: var(--green-800); border: 1px solid var(--green-400); }
.chip-amber { background: var(--amber-100); color: #92400e;        border: 1px solid var(--amber-500); }
.chip-red   { background: var(--red-100);   color: #991b1b;        border: 1px solid var(--red-500);   }
.chip-blue  { background: var(--blue-100);  color: #1e40af;        border: 1px solid var(--blue-500);  }

/* ─── Trace / info cards ─── */
.trace-card {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 14px;
  padding: 1rem 1.25rem;
  margin-bottom: 0.75rem;
  backdrop-filter: blur(8px);
  box-shadow: 0 2px 12px rgba(0,0,0,0.05);
}
.trace-card-header {
  display: flex; align-items: center; gap: 8px;
  font-weight: 600; font-size: 0.88rem; margin-bottom: 0.5rem;
  color: var(--grey-800);
}
.trace-card-body { font-size: 0.83rem; color: var(--grey-600); line-height: 1.55; }

/* ─── Response box ─── */
.response-box {
  background: white;
  border-left: 5px solid var(--green-500);
  border-radius: 0 14px 14px 0;
  padding: 1.4rem 1.5rem;
  margin-top: 1rem;
  box-shadow: 0 4px 20px rgba(16,185,129,0.08);
  font-size: 1rem; line-height: 1.75;
  color: var(--grey-900);
}

/* ─── Guardrail alert ─── */
.guardrail-alert {
  background: linear-gradient(135deg, var(--red-100), #fff5f5);
  border: 1px solid var(--red-500); border-radius: 12px;
  padding: 1rem 1.25rem; margin-top: 0.75rem;
  display: flex; align-items: flex-start; gap: 10px;
}

/* ─── Chat input override ─── */
[data-testid="stChatInput"] textarea {
  font-family: 'Hind Siliguri', 'Inter', sans-serif !important;
  font-size: 1rem !important;
}

/* ─── Example query buttons ─── */
div[data-testid="column"] .stButton > button {
  width: 100%; text-align: left;
  background: var(--card-bg) !important;
  border: 1px solid var(--card-border) !important;
  border-radius: 10px !important;
  color: var(--grey-800) !important;
  font-size: 0.82rem !important;
  padding: 0.55rem 0.85rem !important;
  transition: all 0.18s ease;
}
div[data-testid="column"] .stButton > button:hover {
  border-color: var(--green-500) !important;
  box-shadow: 0 2px 10px rgba(16,185,129,0.15) !important;
  background: var(--green-100) !important;
}

/* ─── Spinner ─── */
.stSpinner > div { border-top-color: var(--green-500) !important; }

/* ─── Metric cards ─── */
[data-testid="metric-container"] {
  background: white; border-radius: 12px;
  border: 1px solid var(--grey-200);
  padding: 0.8rem !important;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Agent runtime (lazy-import so Streamlit doesn't crash on cold import)
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def _load_runtime():
    """
    Imports ADK + agents exactly once per Streamlit process.
    Returns (runner_factory, InvocationContext_class) or raises on missing key.
    """
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types as genai_types
    import sys, os

    # Make project root importable
    root = os.path.dirname(__file__)
    if root not in sys.path:
        sys.path.insert(0, root)

    from agents.agent import root_agent

    session_svc = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        app_name="krishi_bondhu",
        session_service=session_svc,
    )
    return runner, session_svc, genai_types


async def _run_agent(runner, session_svc, genai_types, session_id: str, user_text: str):
    """
    Creates / reuses a session and streams events back.
    Returns (final_text, trace_events_list).
    """
    APP_NAME  = "krishi_bondhu"
    USER_ID   = "streamlit_user"

    # Ensure session exists
    existing = await session_svc.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=session_id
    )
    if existing is None:
        await session_svc.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session_id
        )

    content = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=user_text)]
    )

    trace_events = []
    final_text   = ""

    async for event in runner.run_async(
        user_id=USER_ID, session_id=session_id, new_message=content
    ):
        # Collect trace info
        author = getattr(event, "author", "unknown")
        if hasattr(event, "content") and event.content:
            for part in (event.content.parts or []):
                if hasattr(part, "text") and part.text:
                    trace_events.append({"agent": author, "text": part.text.strip()})
                if hasattr(part, "function_call") and part.function_call:
                    fc = part.function_call
                    trace_events.append({
                        "agent": author,
                        "tool_call": fc.name,
                        "args": dict(fc.args or {}),
                    })
                if hasattr(part, "function_response") and part.function_response:
                    fr = part.function_response
                    trace_events.append({
                        "agent": author,
                        "tool_response": fr.name,
                        "response": fr.response,
                    })

        if event.is_final_response():
            if event.content and event.content.parts:
                final_text = "".join(
                    p.text for p in event.content.parts if hasattr(p, "text") and p.text
                )

    return final_text, trace_events


def run_agent_sync(user_text: str, session_id: str):
    """Synchronous wrapper so Streamlit can call it without managing event loops."""
    runner, session_svc, genai_types = _load_runtime()
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            raise RuntimeError
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(
        _run_agent(runner, session_svc, genai_types, session_id, user_text)
    )


# ─────────────────────────────────────────────────────────────────────────────
# Guardrail helpers (deterministic, no LLM)
# ─────────────────────────────────────────────────────────────────────────────

def apply_guardrails_input(text: str):
    from agents.guardrails import sanitize_input, validate_crop_or_district
    sanitized = sanitize_input(text)
    if sanitized != text:
        return None, "🚫 **Security Alert:** This input was flagged for potential prompt injection and was not sent to the agent."
    clarify = validate_crop_or_district(text)
    if clarify != "OK":
        return None, f"⚠️ **Clarification needed:** {clarify}"
    return text, None


def apply_guardrails_output(text: str):
    from agents.guardrails import filter_banned_chemicals
    filtered = filter_banned_chemicals(text)
    blocked  = filtered != text
    return filtered, blocked


# ─────────────────────────────────────────────────────────────────────────────
# Streamlit UI
# ─────────────────────────────────────────────────────────────────────────────

# Session state init
if "messages"   not in st.session_state: st.session_state.messages   = []
if "session_id" not in st.session_state: st.session_state.session_id = f"sid_{int(time.time())}"
if "metrics"    not in st.session_state:
    st.session_state.metrics = {"queries": 0, "guardrail_triggers": 0, "tool_calls": 0}

# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🌾 কৃষি বন্ধু")
    st.markdown("**Krishi Bondhu**  ·  *Farmer's AI Companion*")
    st.divider()

    st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
    st.markdown("### ⚙️ Agent Architecture")
    st.markdown("""
**Orchestrator** routes queries to:
- 🔬 **Diagnosis Agent** — pest/disease ID
- 📋 **Advisory Agent** — action plans
  - 🌤 `get_weather` tool
  - 💰 `get_market_price` tool
  - ☣️ `check_pesticide_safety` tool
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
    st.markdown("### 🛡️ Active Guardrails")
    st.markdown("""
✅ Prompt-injection filter  
✅ Banned-pesticide output blocker  
✅ Nonsense entity clarifier
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
    st.markdown("### 📊 Session Stats")
    c1, c2 = st.columns(2)
    c1.metric("Queries",    st.session_state.metrics["queries"])
    c2.metric("Tool calls", st.session_state.metrics["tool_calls"])
    c1.metric("Guardrail triggers", st.session_state.metrics["guardrail_triggers"])
    st.markdown('</div>', unsafe_allow_html=True)

    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages   = []
        st.session_state.session_id = f"sid_{int(time.time())}"
        st.rerun()

    st.markdown("---")
    st.caption("Built for *Agents for Good* hackathon · Powered by Google ADK + FastMCP")

# ── Hero ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <div class="hero-title">🌾 কৃষি বন্ধু</div>
  <div class="hero-sub">AI-powered agricultural advice for Bangladeshi smallholder farmers</div>
  <div class="hero-badge">🤖 Multi-agent · 🛡️ Guardrails · 🌐 Bangla & English</div>
</div>
""", unsafe_allow_html=True)

# ── Example queries ────────────────────────────────────────────────────────
EXAMPLES = [
    "আমার আলুর পাতায় বাদামি দাগ, কি করব?",
    "Rangpur-এ এই সপ্তাহে বৃষ্টি হবে কি?",
    "পেঁয়াজের দাম কেমন এখন?",
    "My tomato leaves have dark rings — is it Early Blight?",
    "Is Endosulfan safe to use on vegetables?",
]

st.markdown("**💡 Try an example query:**")
cols = st.columns(len(EXAMPLES))
for i, ex in enumerate(EXAMPLES):
    if cols[i].button(ex, key=f"ex_{i}"):
        st.session_state["_prefill"] = ex
        st.rerun()

st.divider()

# ── Chat history ───────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🧑‍🌾" if msg["role"] == "user" else "🌾"):
        st.markdown(msg["content"], unsafe_allow_html=True)
        if msg.get("trace"):
            with st.expander("🔍 Agent Trace", expanded=False):
                for ev in msg["trace"]:
                    if "tool_call" in ev:
                        st.markdown(
                            f'<span class="chip chip-blue">🔧 Tool: {ev["tool_call"]}</span> '
                            f'`{ev.get("args", {})}`',
                            unsafe_allow_html=True,
                        )
                    elif "tool_response" in ev:
                        st.markdown(
                            f'<span class="chip chip-green">✅ Response: {ev["tool_response"]}</span>',
                            unsafe_allow_html=True,
                        )
                        st.json(ev.get("response", {}), expanded=False)
                    elif "text" in ev and ev.get("agent") not in ("user",):
                        agent_name = ev.get("agent", "agent")
                        color = "chip-amber" if "diagnosis" in agent_name else "chip-green" if "advisory" in agent_name else "chip-blue"
                        st.markdown(
                            f'<span class="chip {color}">🤖 {agent_name}</span> '
                            f'{ev["text"][:200]}{"…" if len(ev["text"]) > 200 else ""}',
                            unsafe_allow_html=True,
                        )
        if msg.get("guardrail"):
            st.warning(msg["guardrail"])

# ── Chat input ─────────────────────────────────────────────────────────────
prefill = st.session_state.pop("_prefill", "")
user_input = st.chat_input(
    "আপনার প্রশ্ন লিখুন… / Type your question…",
    key="chat_input",
) or prefill

if user_input:
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        st.error("⚠️ **GOOGLE_API_KEY not set.** Add it to your `.env` file and restart the app.")
        st.stop()

    # Display user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑‍🌾"):
        st.markdown(user_input)

    st.session_state.metrics["queries"] += 1

    # ── Guardrail: input ──
    safe_input, guardrail_msg = apply_guardrails_input(user_input)

    if guardrail_msg:
        st.session_state.metrics["guardrail_triggers"] += 1
        st.session_state.messages.append({
            "role": "assistant",
            "content": "",
            "guardrail": guardrail_msg,
        })
        with st.chat_message("assistant", avatar="🌾"):
            st.warning(guardrail_msg)
        st.rerun()

    # ── Call agent ──
    with st.chat_message("assistant", avatar="🌾"):
        status_ph = st.empty()
        result_ph = st.empty()

        with st.spinner("🌾 Consulting agricultural experts…"):
            try:
                status_ph.markdown(
                    '<span class="chip chip-blue">⏳ Routing query through multi-agent pipeline…</span>',
                    unsafe_allow_html=True,
                )
                # safe_input was validated by guardrails above; cast to empty string as a
                # fallback to satisfy static type checkers (it will not be None here).
                raw_response, trace = run_agent_sync(safe_input or "", st.session_state.session_id)
            except Exception as exc:
                st.error(f"❌ Agent error: {exc}")
                st.stop()

        status_ph.empty()

        # ── Guardrail: output ──
        final_response, was_blocked = apply_guardrails_output(raw_response)
        if was_blocked:
            st.session_state.metrics["guardrail_triggers"] += 1

        # Count tool calls from trace
        tool_calls_in_trace = sum(1 for ev in trace if "tool_call" in ev)
        st.session_state.metrics["tool_calls"] += tool_calls_in_trace

        # Render agents / tools used as chips
        agents_used = list(dict.fromkeys(
            ev["agent"] for ev in trace if ev.get("agent") and ev.get("agent") != "unknown"
        ))
        tools_used = list(dict.fromkeys(ev["tool_call"] for ev in trace if "tool_call" in ev))

        if agents_used or tools_used:
            chips_html = ""
            for a in agents_used:
                color = "chip-amber" if "diagnosis" in a else "chip-green" if "advisory" in a else "chip-blue"
                chips_html += f'<span class="chip {color}">🤖 {a}</span> '
            for t in tools_used:
                chips_html += f'<span class="chip chip-blue">🔧 {t}</span> '
            st.markdown(chips_html, unsafe_allow_html=True)

        if was_blocked:
            st.markdown(
                '<div class="guardrail-alert">'
                '<span style="font-size:1.4rem">🚫</span>'
                '<div><strong>Banned Chemical Detected – Response Blocked</strong><br>'
                f'{final_response}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="response-box">{final_response}</div>',
                unsafe_allow_html=True,
            )

        # Agent trace expander
        if trace:
            with st.expander("🔍 Full Agent Trace (demo transparency)", expanded=False):
                for ev in trace:
                    if "tool_call" in ev:
                        st.markdown(
                            f'**🔧 Tool called:** `{ev["tool_call"]}` by `{ev["agent"]}`  \n'
                            f'**Args:** `{ev.get("args", {})}`'
                        )
                    elif "tool_response" in ev:
                        st.markdown(f'**✅ Tool response:** `{ev["tool_response"]}`')
                        st.json(ev.get("response", {}), expanded=False)
                    elif "text" in ev:
                        agent = ev.get("agent", "agent")
                        color = "chip-amber" if "diagnosis" in agent else "chip-green" if "advisory" in agent else "chip-blue"
                        st.markdown(
                            f'<span class="chip {color}">🤖 {agent}</span>',
                            unsafe_allow_html=True,
                        )
                        st.caption(ev["text"][:400] + ("…" if len(ev["text"]) > 400 else ""))

    # Save to history
    st.session_state.messages.append({
        "role": "assistant",
        "content": final_response,
        "trace": trace,
        "guardrail": "🚫 Banned chemical detected and blocked." if was_blocked else None,
    })
    st.rerun()
