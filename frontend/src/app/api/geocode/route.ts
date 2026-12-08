import { NextRequest, NextResponse } from "next/server";
// @ts-expect-error - tz-lookup ships no types
import tzlookup from "tz-lookup";

export const runtime = "nodejs";

interface NominatimResult {
  lat: string;
  lon: string;
  display_name: string;
  type?: string;
  addresstype?: string;
}

export async function GET(req: NextRequest) {
  const q = req.nextUrl.searchParams.get("q")?.trim();
  if (!q || q.length < 2) {
    return NextResponse.json({ results: [] });
  }

  const app = process.env.NOMINATIM_APP || "vedic-kundali";
  const url =
    "https://nominatim.openstreetmap.org/search?format=jsonv2&limit=6&accept-language=en&q=" +
    encodeURIComponent(q);

  try {
    const res = await fetch(url, {
      headers: {
        // OSM policy: identify the client generically, no personal data.
        "User-Agent": `${app}/1.0 (vedic kundali geocoder)`,
      },
      // Avoid caching rapidly-typed queries at the edge aggressively.
      next: { revalidate: 86400 },
    });
    if (!res.ok) {
      return NextResponse.json({ results: [], error: `geocoder ${res.status}` }, { status: 200 });
    }
    const data = (await res.json()) as NominatimResult[];
    const results = data.map((r) => {
      const lat = parseFloat(r.lat);
      const lon = parseFloat(r.lon);
      let timezone = "";
      try {
        timezone = tzlookup(lat, lon);
      } catch {
        timezone = "";
      }
      return { label: r.display_name, latitude: lat, longitude: lon, timezone };
    });
    return NextResponse.json({ results });
  } catch (e) {
    return NextResponse.json({ results: [], error: String(e) }, { status: 200 });
  }
}
