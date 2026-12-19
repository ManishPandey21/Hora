// Served under a sub-path when it shares a domain with another site (e.g. "/hora" on
// vanshavali.app); see src/lib/site.ts. Empty or unset: served at the root.
const basePath = (process.env.NEXT_PUBLIC_BASE_PATH ?? "").trim().replace(/\/+$/, "");

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  ...(basePath ? { basePath } : {}),
};

export default nextConfig;
