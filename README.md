# ⚡ Exadata DBA Simulator

A risk-free, **AI-powered** lab that simulates a full Oracle Exadata cluster in the
browser. DBAs practice real CellCLI, SQL, ASMCMD and SRVCTL commands, take an
animated architecture tour, run guided labs, and safely inject and heal production
faults — with an OpenAI-powered coach that explains every command, output, and
concept in context.

> Practice → Break → Diagnose → Understand.

---

## ✨ Features

| Module | What it does |
|--------|--------------|
| 🏠 **Dashboard** | Live KPIs — DB nodes, storage cells, flash-cache hit %, IOPS, Smart Scan, alerts |
| 💻 **Practice Terminal** | Five simulated interfaces (CellCLI · SQL · ASMCMD · SRVCTL · DCLI) with realistic output + a Learn panel |
| 📚 **Guided Labs** | Real-world scenarios (health check, Smart Scan, disk failure, IORM) with step checkpoints |
| 🏗️ **Architecture Explorer** | Animated, step-by-step tour of the Exadata stack |
| ⚡ **Fault Lab** | Inject six production faults, diagnose them, then heal |
| 🤖 **AI Coach** | Context-aware tutor that knows the live cluster state |

### AI-powered features (bring your own OpenAI key)
- 🧠 **Explain this output** — the AI explains any command result in context
- 🤖 **Simulate with AI** — generates realistic output for commands the static engine doesn't know
- 🧠 **Architecture analogies** — explain any component with a vivid analogy
- 💬 **AI Coach** chat with model picker + streaming

---

## 🚀 Quick start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL Streamlit prints (default `http://localhost:8501`).

To enable the AI features, paste your **OpenAI API key** (`sk-...`) into the sidebar.
The key lives only in your browser session — it is never stored or written to disk.

---

## 🧱 Project structure

```
app.py                 Streamlit UI — 6 pages, theme, animated diagram
simulator_engine.py    Command processor + knowledge base (LEARN_DB, GUIDED_LABS, FAULT_DEFS)
ai_client.py           Central OpenAI helper (streaming, model choice, prompts)
.streamlit/config.toml Theme + server config
exadata-simulator.html Standalone single-file HTML version
INFOGRAPHIC_CONCEPT.md Design/infographic brief
```

---

## 🛠️ Tech stack

Python 3.11 · Streamlit · OpenAI SDK · custom CSS theme · runs locally in the browser.

---

## 🔐 Notes

- Your OpenAI key is session-only and never persisted.
- Models supported: `gpt-4o-mini` (default), `gpt-4o`, `gpt-4.1-mini`, `gpt-4.1`.
- The simulator is for **learning** — it imitates Exadata behaviour and does not
  connect to any real hardware.
