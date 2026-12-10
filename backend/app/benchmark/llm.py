"""Minimal Python LLM client for the benchmark (Anthropic or OpenAI).

Mirrors the frontend lib/llm.ts: reads ANTHROPIC_API_KEY (or HORA_ANTHROPIC_API_KEY,
for hosts that reserve the standard name) / OPENAI_API_KEY, honours ANTHROPIC_BASE_URL
(HORA_ANTHROPIC_BASE_URL with the alternative key) / OPENAI_BASE_URL (so it can point
at a gateway or a local mock),
and only ever receives the pre-computed, anonymised chart JSON — never raw birth data.
"""

from __future__ import annotations

import json
import os
import urllib.request


def anthropic_config() -> tuple[str, str] | None:
    """(key, base URL). A host-set ANTHROPIC_BASE_URL is never used with the
    alternative HORA_ANTHROPIC_API_KEY."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"], os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    if os.environ.get("HORA_ANTHROPIC_API_KEY"):
        return (os.environ["HORA_ANTHROPIC_API_KEY"],
                os.environ.get("HORA_ANTHROPIC_BASE_URL", "https://api.anthropic.com"))
    return None


def has_llm() -> bool:
    return bool(anthropic_config() or os.environ.get("OPENAI_API_KEY"))


def provider() -> str | None:
    if anthropic_config():
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    return None


def _post(url: str, headers: dict, payload: dict, timeout: float) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def complete(system: str, user: str, max_tokens: int = 16000, timeout: float = 600.0) -> str:
    """Return the model's text completion. Raises on failure or if no key is set."""
    anthropic = anthropic_config()
    if anthropic:
        key, base = anthropic
        data = _post(
            f"{base}/v1/messages",
            {
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            {
                "model": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
                "max_tokens": max_tokens,
                # Current models think by default (Sonnet 5.5 at effort "high"), and
                # thinking tokens count against max_tokens, so a small budget can be
                # spent before the JSON is finished. Mirrors lib/llm.ts; override
                # with ANTHROPIC_EFFORT.
                "output_config": {"effort": os.environ.get("ANTHROPIC_EFFORT", "medium")},
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
            timeout,
        )
        text = "".join(c.get("text", "") for c in data.get("content", []))
        stop = data.get("stop_reason")
        # A cut-off answer is unusable here (callers parse JSON), so fail clearly
        # instead of handing back empty or truncated text.
        if stop == "max_tokens" or not text.strip():
            raise RuntimeError(f"Anthropic returned incomplete output (stop_reason: {stop}, max_tokens: {max_tokens})")
        return text

    if os.environ.get("OPENAI_API_KEY"):
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com")
        data = _post(
            f"{base}/v1/chat/completions",
            {
                "authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                "content-type": "application/json",
            },
            {
                "model": os.environ.get("OPENAI_MODEL", "gpt-4o"),
                "max_tokens": max_tokens,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout,
        )
        return data["choices"][0]["message"]["content"]

    raise RuntimeError("no LLM configured (set ANTHROPIC_API_KEY or OPENAI_API_KEY)")


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model response (handles ```json fences)."""
    s = text.strip()
    if "```" in s:
        # take the content of the first fenced block
        parts = s.split("```")
        for seg in parts:
            seg = seg.strip()
            if seg.startswith("json"):
                seg = seg[4:].strip()
            if seg.startswith("{"):
                s = seg
                break
    start = s.find("{")
    end = s.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found in model response")
    return json.loads(s[start : end + 1])
