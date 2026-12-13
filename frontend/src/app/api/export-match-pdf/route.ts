import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

const BACKEND = process.env.BACKEND_URL || "http://localhost:8000";

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON body" }, { status: 400 });
  }

  try {
    const res = await fetch(`${BACKEND}/api/export-match-pdf`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    });
    if (!res.ok) {
      const text = await res.text();
      return NextResponse.json({ error: "pdf render failed", detail: text }, { status: res.status });
    }
    const buf = await res.arrayBuffer();
    const disposition = res.headers.get("Content-Disposition") || 'attachment; filename="matching_report.pdf"';
    return new NextResponse(buf, {
      status: 200,
      headers: {
        "Content-Type": "application/pdf",
        "Content-Disposition": disposition,
      },
    });
  } catch (e) {
    return NextResponse.json(
      { error: "Could not reach the engine for PDF export.", detail: String(e) },
      { status: 502 },
    );
  }
}
