import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

const BACKEND = process.env.BACKEND_URL || "http://localhost:8000";
const ALLOWED = new Set(["dataset", "audit", "run", "evaluate", "report"]);

async function forward(req: NextRequest, action: string, method: "GET" | "POST") {
  if (!ALLOWED.has(action)) {
    return NextResponse.json({ error: `unknown benchmark action '${action}'` }, { status: 404 });
  }
  const init: RequestInit = {
    method,
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
  };
  if (method === "POST") {
    init.body = (await req.text()) || "{}";
  }
  try {
    const res = await fetch(`${BACKEND}/api/benchmark/${action}`, init);
    const text = await res.text();
    return new NextResponse(text, {
      status: res.status,
      headers: { "Content-Type": "application/json" },
    });
  } catch (e) {
    return NextResponse.json(
      { error: "Could not reach the engine for the benchmark request.", detail: String(e) },
      { status: 502 },
    );
  }
}

export async function GET(req: NextRequest, ctx: { params: Promise<{ action: string }> }) {
  const { action } = await ctx.params;
  return forward(req, action, "GET");
}

export async function POST(req: NextRequest, ctx: { params: Promise<{ action: string }> }) {
  const { action } = await ctx.params;
  return forward(req, action, "POST");
}
