# Exadata DBA Simulator — Infographic Concept & Building Blocks

A ready-to-design brief. Each "PANEL" below = one block of the infographic.
All numbers, icons and colors are taken directly from the actual app.

---

## PANEL 0 — TITLE / HERO

- **Product name:** ⚡ Exadata DBA Simulator
- **Tagline:** *"Learn Oracle Exadata by doing — a risk-free, AI-powered practice lab."*
- **One-liner:** An interactive Streamlit app that simulates a real Oracle Exadata
  cluster so DBAs can run commands, break things on purpose, and learn — with an
  OpenAI tutor woven through every screen.
- **Hero visual:** the animated stack → 2 DB nodes ▸ InfiniBand fabric ▸ 3 storage cells.

---

## PANEL 1 — THE BIG IDEA (Why it exists)

| Problem | This Simulator |
|---------|----------------|
| Real Exadata costs millions — no safe place to practice | Fully simulated cluster in the browser |
| Beginners fear breaking production | Inject faults & heal them, zero risk |
| Docs are dry & abstract | "Do & Learn" — output + explanation side by side |
| No mentor at 3 AM | Built-in AI Exadata Coach (your OpenAI key) |

**Theme:** *Practice → Break → Diagnose → Understand.*

---

## PANEL 2 — THE 3 BUILDING BLOCKS (Technical architecture)

```
┌────────────────────────────────────────────────────────────┐
│  app.py            UI layer — 6 pages, theme, navigation     │  ~1,100 lines
├────────────────────────────────────────────────────────────┤
│  simulator_engine.py   Brain — command processor + knowledge │  ~1,350 lines
├────────────────────────────────────────────────────────────┤
│  ai_client.py      AI layer — one shared OpenAI service      │  ~200 lines
└────────────────────────────────────────────────────────────┘
        Streamlit  ·  Python 3.11  ·  OpenAI SDK
```

- **app.py** → everything the user sees (Streamlit widgets + custom CSS theme).
- **simulator_engine.py** → pure logic: turns a typed command into realistic
  output + structured "learn content." No UI, no AI — testable on its own.
- **ai_client.py** → single entry point (`ask_ai`) every AI feature calls.

---

## PANEL 3 — THE 6 MODULES (Feature map — use as a 2×3 icon grid)

| Icon | Module | What it does |
|------|--------|--------------|
| 🏠 | **Dashboard** | Live KPIs: DB nodes, cells, flash hit %, IOPS, Smart Scan, alerts |
| 💻 | **Practice Terminal** | Type commands → simulated output + Learn panel + AI explain |
| 📚 | **Guided Labs** | Step-by-step real-world scenarios with checkpoints |
| 🏗️ | **Architecture Explorer** | Animated guided tour + deep-dive component cards |
| ⚡ | **Fault Lab** | Inject production faults, diagnose, then heal |
| 🤖 | **AI Coach** | Chat tutor that knows the live cluster state |

---

## PANEL 4 — THE SIMULATED EXADATA STACK (Domain diagram)

This is the topology the app models — perfect for the central infographic visual.

```
        COMPUTE LAYER  (Oracle RAC + Grid Infrastructure)
        ┌─────────────┐        ┌─────────────┐
        │  🖥️ db01    │        │  🖥️ db02    │   2 nodes, HA
        │  DB·ASM·CRS │        │  DB·ASM·CRS │
        └─────────────┘        └─────────────┘
                 ╲                    ╱
        ⚡ InfiniBand / RoCE — 100 Gb RDMA Fabric   ← data flows here
                 ╱          │           ╲
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │ 📦 CELL01│  │ 📦 CELL02│  │ 📦 CELL03│   3 storage cells
        │ CELLSRV  │  │ CELLSRV  │  │ CELLSRV  │   = Smart Scan engine
        │ ⚡ Flash │  │ ⚡ Flash │  │ ⚡ Flash │   = NVMe cache
        │ 🗄️ HDD   │  │ 🗄️ HDD   │  │ 🗄️ HDD   │   = GridDisks (ASM)
        └──────────┘  └──────────┘  └──────────┘
        INTELLIGENT STORAGE LAYER
```

**8 architecture concepts taught:** Database Nodes · Storage Cells · InfiniBand/RDMA
· Smart Scan · Flash Cache · ASM · IORM · Clusterware.

---

## PANEL 5 — THE 5 TERMINAL INTERFACES (Hands-on practice)

| Interface | Prompt | Example command |
|-----------|--------|-----------------|
| **CellCLI** | `CellCLI>` | `LIST CELL`, `LIST FLASHCACHE DETAIL` |
| **SQL** | `SQL>` | `SELECT * FROM V$CELL`, `GV$ASM_OPERATION` |
| **ASMCMD** | `ASMCMD>` | `lsdg`, `lsdsk`, `du` |
| **SRVCTL / CRSCTL** | `[grid@db01]$` | `crsctl stat res -t`, `olsnodes` |
| **DCLI** | `[oracle@db01]$ dcli` | `dcli -g cell_group hostname` |

Every recognized command returns **realistic output** + a **Learn panel**
(Purpose · Key Concepts · Pitfall · Real-world · Try Next).

---

## PANEL 6 — THE KNOWLEDGE ENGINE (Data model)

Three structured datasets power all teaching content:

| Dataset | Count | Holds |
|---------|-------|-------|
| 📖 **LEARN_DB** | ~22 commands | Title, purpose, concepts, pitfalls, real-world, try-next, tags |
| 🧪 **GUIDED_LABS** | 4 labs / 23 steps | Scenario, instruction, hint, checkpoint, "what you'll learn" |
| 💥 **FAULT_DEFS** | 6 faults | Symptoms, diagnosis commands, remediation, severity |

**Learn-card anatomy (good repeatable visual):**
`🎯 Purpose → 💡 Concepts → ⚠️ Pitfall → 🏭 Real-world → 🎯 Try Next → 🏷️ Tags`

---

## PANEL 7 — THE 4 GUIDED LABS (Scenario ladder)

| # | Lab | Level | Time | Story |
|---|-----|-------|------|-------|
| 1 | 🏥 First Day Health Check | 🟢 Beginner | 15 min | Your first morning shift — full cluster check |
| 2 | 🔍 Smart Scan: Is It Working? | 🟡 Intermediate | 20 min | A 500 GB scan is slow — prove offload is firing |
| 3 | 🚨 Disk Failure at 3 AM | 🟡 Intermediate | 25 min | On-call page — run the incident playbook |
| 4 | ⚖️ Taming Workloads with IORM | 🔴 Advanced | 20 min | ETL is killing OLTP — isolate with IORM |

Difficulty arc: 🟢 → 🟡 → 🟡 → 🔴.

---

## PANEL 8 — THE 6 FAULTS (Break & fix lab)

| Icon | Fault | Severity | Teaches |
|------|-------|----------|---------|
| 💾 | Physical Disk Failure | 🔴 CRITICAL | ASM rebalance, griddisk drop |
| 🖥️ | Storage Cell Offline | 🔴 CRITICAL | Reduced redundancy, failover |
| ⚡ | Flash Cache Degraded | 🟡 WARNING | Hit-ratio collapse, cache pollution |
| 🔥 | High CPU on DB Nodes | 🟡 WARNING | Runaway sessions, kill session |
| 🌀 | ASM Rebalance Storm | 🟡 WARNING | Rebalance power vs I/O impact |
| 🔌 | InfiniBand Degraded | 🔴 CRITICAL | Smart Scan efficiency drop |

Flow: **⚡ Inject → 🔍 Diagnose (in Terminal) → 🩹 Heal.**

---

## PANEL 9 — THE AI LAYER (How the OpenAI key powers it)

Central service `ai_client.ask_ai()` — streaming, model choice, key validation,
context-aware prompts.

| Where | AI feature |
|-------|-----------|
| 💻 Terminal | 🧠 **Explain this output** — explains the exact result in context |
| 💻 Terminal | 🤖 **Simulate with AI** — generates output for unknown commands |
| 🏗️ Architecture | 🧠 **Explain with an analogy** on any component |
| 🤖 AI Coach | Chat tutor that's fed the live cluster state |
| ⚙️ Sidebar | Model picker · streaming toggle · 🔍 Test key |

**Models:** `gpt-4o-mini` (default) · `gpt-4o` · `gpt-4.1-mini` · `gpt-4.1`
**Context fed to AI:** every cell's status/CPU/flash + active faults → answers
reference *your* current cluster, not generic theory.

---

## PANEL 10 — USER JOURNEY (Flow arrows)

```
   🏠 See cluster health
        ↓
   🏗️ Tour the architecture (animated, step-by-step)
        ↓
   💻 Practice commands  ←──────────┐
        ↓                           │ "Try Next" / Quick Start
   📚 Run a guided lab               │ (one click → auto-runs)
        ↓                           │
   ⚡ Inject a fault → diagnose ─────┘
        ↓
   🤖 Ask the AI Coach to go deeper
```

---

## PANEL 11 — TECH STACK (Footer strip)

`Python 3.11` · `Streamlit 1.56` · `OpenAI SDK 2.24` · Custom CSS theme ·
Session-only API key (never stored) · Runs locally, browser-based.

---

## PANEL 12 — VISUAL IDENTITY (Give to your designer)

**Color palette**

| Role | Hex | Swatch use |
|------|-----|-----------|
| Oracle Red (primary) | `#C74634` | Headers, accents |
| Deep Red | `#9b2226` | Gradient end |
| Purple | `#6e40c9` | AI / gradient |
| Blue | `#0969da` / `#2563eb` | DB nodes, info |
| Teal / Cyan | `#0891b2` / `#06b6d4` | InfiniBand fabric |
| Cell Purple | `#5b2a9e` | Storage cells |
| Amber (highlight) | `#ffd166` | Active / glow |
| Success Green | `#1a7f37` | Healthy state |
| Warning | `#9a6700` | Caution |
| Dark Panel | `#161c3a` → `#0e1224` | Diagram background |

**Gradients:** header = red→purple→blue (animated). DB node = blue. Cell = purple.
Fabric = cyan with flowing dots.

**Typography:** bold sans for headers; monospace (`Cascadia Code`) for terminal/commands.
**Iconography:** flat emoji set already used — ⚡🖥️📦🗄️🔍💨⚖️🌐🤖🧪💥.

---

## PANEL 13 — KEY NUMBERS (Big-stat callouts)

> **2** DB nodes  ·  **3** storage cells  ·  **5** command interfaces
> **6** learning modules  ·  **8** architecture concepts  ·  **22** documented commands
> **4** guided labs (**23** steps)  ·  **6** injectable faults  ·  **4** AI models
> **100 Gb** InfiniBand  ·  **0** risk to production

---

## SUGGESTED INFOGRAPHIC LAYOUT (top → bottom)

1. **Hero band** — title + tagline + the stack visual (Panel 0/4)
2. **"Why" strip** — 4 problem→solution pairs (Panel 1)
3. **Center spine** — the Exadata stack diagram (Panel 4) as the focal art
4. **3 building blocks** — file architecture (Panel 2)
5. **6-module icon grid** (Panel 3)
6. **Two side columns** — Labs (Panel 7) + Faults (Panel 8)
7. **AI layer band** — highlight the OpenAI integration (Panel 9)
8. **Journey arrows** (Panel 10)
9. **Big-stats row** (Panel 13)
10. **Footer** — tech stack + palette (Panel 11/12)
```
