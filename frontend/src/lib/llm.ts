// Shared server-side LLM helper. Never called from the client.
// Receives only pre-computed JSON / text — never raw birth data for math.
//
// Responses are streamed (SSE) and accumulated: long reports can take minutes
// to generate, and a non-streaming request would only send its headers when
// generation finishes, tripping Node's default 300 s headers timeout.

/**
 * Anthropic credentials. ANTHROPIC_API_KEY is the standard name; some hosts
 * (e.g. cloud agent sandboxes) reserve it and set ANTHROPIC_BASE_URL for their
 * own use, so HORA_ANTHROPIC_API_KEY is accepted as an alternative. With the
 * alternative name, only HORA_ANTHROPIC_BASE_URL can change the endpoint: a
 * host-set ANTHROPIC_BASE_URL is never used with it.
 */
export function anthropicConfig(): { key: string; base: string } | null {
  if (process.env.ANTHROPIC_API_KEY) {
    return { key: process.env.ANTHROPIC_API_KEY, base: process.env.ANTHROPIC_BASE_URL || "https://api.anthropic.com" };
  }
  if (process.env.HORA_ANTHROPIC_API_KEY) {
    return { key: process.env.HORA_ANTHROPIC_API_KEY, base: process.env.HORA_ANTHROPIC_BASE_URL || "https://api.anthropic.com" };
  }
  return null;
}

export function hasLLM(): boolean {
  return !!anthropicConfig() || !!process.env.OPENAI_API_KEY;
}

/** Read an SSE body, calling onData with each event's parsed JSON payload. */
async function readSSE(res: Response, onData: (d: Record<string, unknown>) => void) {
  const reader = res.body!.getReader();
  const dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let nl: number;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (!line.startsWith("data:")) continue;
      const payload = line.slice(5).trim();
      if (!payload || payload === "[DONE]") continue;
      try {
        onData(JSON.parse(payload));
      } catch {
        /* ignore keep-alives / partial noise */
      }
    }
  }
}

export async function llmComplete(
  system: string,
  user: string,
  maxTokens = 2000,
): Promise<string> {
  const anthropic = anthropicConfig();
  if (anthropic) {
    const res = await fetch(`${anthropic.base}/v1/messages`, {
      method: "POST",
      headers: {
        "x-api-key": anthropic.key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
      },
      body: JSON.stringify({
        model: process.env.ANTHROPIC_MODEL || "claude-sonnet-5-5",
        max_tokens: maxTokens,
        // Current models think by default (Sonnet 5.5 at effort "high"), and
        // thinking tokens count against max_tokens: on a large chart prompt the
        // whole budget can go to thinking with no report text left. An explicit
        // effort keeps thinking proportionate; override with ANTHROPIC_EFFORT.
        output_config: { effort: process.env.ANTHROPIC_EFFORT || "medium" },
        system,
        messages: [{ role: "user", content: user }],
        stream: true,
      }),
    });
    if (!res.ok) throw new Error(`Anthropic ${res.status}: ${await res.text()}`);
    // Tolerate a gateway/mock that ignores `stream` and returns plain JSON.
    if (!(res.headers.get("content-type") || "").includes("event-stream")) {
      const data = await res.json();
      return (data.content ?? []).map((c: { text?: string }) => c.text ?? "").join("");
    }
    let text = "";
    let err = "";
    let stopReason = "";
    await readSSE(res, (d) => {
      if (d.type === "message_delta") {
        stopReason = ((d.delta as { stop_reason?: string })?.stop_reason) ?? stopReason;
      } else if (d.type === "content_block_delta") {
        const delta = d.delta as { type?: string; text?: string };
        if (delta?.type === "text_delta") text += delta.text ?? "";
      } else if (d.type === "error") {
        err = JSON.stringify(d.error);
      }
    });
    if (err && !text) throw new Error(`Anthropic stream error: ${err}`);
    // Never hand back an empty "success": callers treat "" as a finished report.
    if (!text.trim()) throw new Error(`Anthropic returned no text (stop_reason: ${stopReason || "unknown"})`);
    return text;
  }

  if (process.env.OPENAI_API_KEY) {
    const base = process.env.OPENAI_BASE_URL || "https://api.openai.com";
    const res = await fetch(`${base}/v1/chat/completions`, {
      method: "POST",
      headers: {
        authorization: `Bearer ${process.env.OPENAI_API_KEY}`,
        "content-type": "application/json",
      },
      body: JSON.stringify({
        model: process.env.OPENAI_MODEL || "gpt-4o",
        temperature: 0.6,
        max_tokens: maxTokens,
        messages: [
          { role: "system", content: system },
          { role: "user", content: user },
        ],
        stream: true,
      }),
    });
    if (!res.ok) throw new Error(`OpenAI ${res.status}: ${await res.text()}`);
    if (!(res.headers.get("content-type") || "").includes("event-stream")) {
      const data = await res.json();
      return data.choices?.[0]?.message?.content ?? "";
    }
    let text = "";
    await readSSE(res, (d) => {
      const choices = d.choices as { delta?: { content?: string } }[] | undefined;
      text += choices?.[0]?.delta?.content ?? "";
    });
    return text;
  }

  throw new Error("no LLM configured");
}
