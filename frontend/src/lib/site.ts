/**
 * Where this app is served and how it links back to Vanshavali. Both are read at build time
 * (Next.js inlines NEXT_PUBLIC_* values into the client bundle).
 *
 * - NEXT_PUBLIC_BASE_PATH: the sub-path Hora is served under when it shares a domain with another
 *   site, e.g. "/hora" on vanshavali.app. Empty when Hora has its own (sub)domain. next.config.mjs
 *   uses the same value as `basePath`; Next.js prefixes pages, links and assets itself, but not
 *   fetch() calls, so every call to this app's own /api routes goes through `apiPath`.
 * - NEXT_PUBLIC_VANSHAVALI_URL: the Vanshavali site Hora is part of, e.g. "https://vanshavali.app".
 *   When set, a bar above the app links back to it and to its Donate (support) section. Only a plain
 *   HTTPS address without credentials is accepted; anything else hides the bar.
 */

/** Normalise a base path: "" or "/segment[/segment…]" with no trailing slash. */
export function normaliseBasePath(value: string | undefined): string {
  const v = (value ?? "").trim().replace(/\/+$/, "");
  if (!v) return "";
  if (!/^\/[A-Za-z0-9._~\-/]*$/.test(v) || v.includes("//")) return "";
  return v;
}

export const BASE_PATH = normaliseBasePath(process.env.NEXT_PUBLIC_BASE_PATH);

/** Address of one of this app's own API routes ("/api/…"), under the base path. */
export function apiPath(route: string, base: string = BASE_PATH): string {
  return `${base}${route}`;
}

export interface VanshavaliLinks {
  home: string;
  donate: string;
}

/** Links back to Vanshavali, or null when no valid address is configured. */
export function vanshavaliLinks(configured: string | undefined = process.env.NEXT_PUBLIC_VANSHAVALI_URL): VanshavaliLinks | null {
  const value = configured?.trim();
  if (!value) return null;
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    return null;
  }
  if (url.protocol !== "https:" || url.username || url.password) return null;
  const origin = url.origin;
  const path = url.pathname.replace(/\/+$/, "");
  return { home: `${origin}${path}/`, donate: `${origin}${path}/about#support` };
}
