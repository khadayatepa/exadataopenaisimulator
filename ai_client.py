"""
ai_client.py — Central OpenAI helper for the Exadata Simulator.

Every AI-powered feature in the app routes through here so that model choice,
streaming, key validation, error handling and prompt-building live in ONE place.

Nothing in this module imports Streamlit — it takes the API key as an argument,
which keeps it decoupled and unit-testable.
"""

from __future__ import annotations

from typing import Iterator

# ── Models the user can pick from in the sidebar ───────────────────────────────
# gpt-4o-mini is the cheapest/fastest and stays the default (matches the original
# app). The others are available for users who want stronger answers.
AI_MODELS = ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"]
DEFAULT_MODEL = "gpt-4o-mini"


def is_valid_key(api_key: str | None) -> bool:
    """Cheap, offline sanity check — does it *look* like a key?"""
    return bool(api_key) and api_key.startswith("sk-")


def get_client(api_key: str):
    """Build an OpenAI client. Raises ImportError if the package is missing."""
    from openai import OpenAI
    return OpenAI(api_key=api_key)


def test_key(api_key: str) -> tuple[bool, str]:
    """
    Make a tiny 1-token call to confirm the key actually works.
    Returns (ok, message).
    """
    if not is_valid_key(api_key):
        return False, "Key must start with 'sk-'."
    try:
        client = get_client(api_key)
        client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=1,
        )
        return True, "Key is valid and working."
    except Exception as e:  # noqa: BLE001 — surface any auth/network error to the UI
        return False, str(e)


def ask_ai(
    api_key: str,
    system: str,
    messages: list[dict],
    *,
    model: str = DEFAULT_MODEL,
    stream: bool = True,
    temperature: float = 0.4,
    max_tokens: int = 900,
) -> str | Iterator[str]:
    """
    Single entry point for every AI call in the app.

    `messages` is the conversation WITHOUT the system message (it's prepended here).

    When stream=True returns a generator yielding text chunks (use with
    st.write_stream). When stream=False returns the full string.

    On error, returns a human-readable error string (non-streaming) so callers
    never have to wrap this in try/except themselves.
    """
    full_messages = [{"role": "system", "content": system}] + messages

    try:
        client = get_client(api_key)
    except ImportError:
        msg = "⚠️ The `openai` package isn't installed. Run: `pip install openai`"
        return msg if not stream else _single_chunk(msg)

    if stream:
        return _stream_chunks(
            client, model, full_messages, temperature, max_tokens
        )

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content or ""
    except Exception as e:  # noqa: BLE001
        return f"❌ OpenAI error: {e}\n\nCheck your API key, selected model, and network."


def _stream_chunks(client, model, messages, temperature, max_tokens) -> Iterator[str]:
    """Yield content deltas; degrade gracefully to an error chunk on failure."""
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        for chunk in resp:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
    except Exception as e:  # noqa: BLE001
        yield f"\n\n❌ OpenAI error: {e}\n\nCheck your API key, selected model, and network."


def _single_chunk(text: str) -> Iterator[str]:
    yield text


# ── Prompt builders — keep wording consistent across every feature ─────────────

def sim_state_summary(sim: dict) -> str:
    """A compact, current snapshot of the simulator the model can reason over."""
    cells = sim.get("cells", [])
    faults = sim.get("faults", {})
    lines = []
    for c in cells:
        lines.append(
            f"- {c['name']}: status={c['status']}, cpu={c['cpu']}%, "
            f"iops={c['iops']}, flash_hit={c['flash_hit']}%, temp={c['temp']}C"
        )
    cell_block = "\n".join(lines) if lines else "- (no cell data)"
    fault_block = ", ".join(faults.keys()) if faults else "none"
    return f"Storage cells:\n{cell_block}\nActive injected faults: {fault_block}"


EXPLAIN_SYSTEM = (
    "You are an expert Oracle Exadata DBA tutor embedded in an interactive "
    "simulator. The user just ran a command and got some output. Explain, in a "
    "focused and practical way, what THIS specific output means: what each "
    "important field/line tells them, whether it indicates a healthy or unhealthy "
    "state, and the single most useful next step. Be concise (under ~250 words). "
    "Use markdown: bold key terms, short bullets, and code spans for commands. "
    "Do not invent fields that aren't in the output."
)


def build_explain_messages(tab: str, cmd: str, output: str, sim: dict) -> list[dict]:
    return [{
        "role": "user",
        "content": (
            f"Current simulator state:\n{sim_state_summary(sim)}\n\n"
            f"Interface: {tab}\n"
            f"Command run:\n{cmd}\n\n"
            f"Output produced:\n```\n{output}\n```\n\n"
            "Explain what this output means and what I should do next."
        ),
    }]


SIMULATE_SYSTEM = (
    "You are an Oracle Exadata environment (storage cells, ASM, Grid "
    "Infrastructure, and an Oracle RAC database). The user typed a command in the "
    "given interface that the static simulator does not have a canned response "
    "for. Produce ONLY the realistic raw terminal/console output that this command "
    "would actually produce on a healthy 2-node, 3-cell Exadata X9M system — "
    "matching real Exadata formatting and column layout. Do NOT add explanations, "
    "commentary, headings, or markdown code fences. If the command is invalid for "
    "this interface, return the realistic error message the interface would give."
)


def build_simulate_messages(tab: str, cmd: str, sim: dict) -> list[dict]:
    return [{
        "role": "user",
        "content": (
            f"Current simulator state:\n{sim_state_summary(sim)}\n\n"
            f"Interface: {tab}\n"
            f"Command:\n{cmd}\n\n"
            "Return only the raw output this command would produce."
        ),
    }]
