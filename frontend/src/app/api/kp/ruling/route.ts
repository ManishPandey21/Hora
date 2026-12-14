import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

const BACKEND = process.env.BACKEND_URL || "http://localhost:8000";

/** KP Ruling Planets for now: forwards only the coordinates, node type and the ayanamsa to restore. */
export async function POST(req: NextRequest) {
  let body: { latitude?: unknown; longitude?: unknown; ayanamsa?: unknown; node_type?: unknown };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON body" }, { status: 400 });
  }
  const { latitude, longitude, ayanamsa, node_type } = body ?? {};
  if (typeof latitude !== "number" || typeof longitude !== "number") {
    return NextResponse.json({ error: "latitude and longitude are required" }, { status: 400 });
  }
  try {
    const res = await fetch(`${BACKEND}/api/kp/ruling`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ latitude, longitude, ...(typeof ayanamsa === "string" ? { ayanamsa } : {}),
                           ...(node_type === "true" || node_type === "mean" ? { node_type } : {}) }),
      cache: "no-store",
    });
    const data = await res.json().catch(() => ({ error: "unexpected reply from the calculation engine" }));
    return NextResponse.json(data, { status: res.status });
  } catch (e) {
    return NextResponse.json({ error: "Could not reach the calculation engine.", detail: String(e) }, { status: 502 });
  }
}
