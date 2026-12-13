import { NextRequest, NextResponse } from "next/server";
// @ts-expect-error - tz-lookup ships no types
import tzlookup from "tz-lookup";

export const runtime = "nodejs";

/** IANA time zone for a coordinate, computed locally (no outside service). */
export function GET(req: NextRequest) {
  const lat = Number(req.nextUrl.searchParams.get("lat"));
  const lon = Number(req.nextUrl.searchParams.get("lon"));
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
    return NextResponse.json({ error: "lat and lon are required" }, { status: 400 });
  }
  try {
    return NextResponse.json({ timezone: tzlookup(lat, lon) as string });
  } catch {
    return NextResponse.json({ timezone: "" });
  }
}
