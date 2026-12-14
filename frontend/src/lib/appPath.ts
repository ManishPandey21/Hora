/** Prefix browser requests when this app is mounted below a site path. */
export function appPath(path: string): string {
  return `${process.env.NEXT_PUBLIC_BASE_PATH || ""}${path}`;
}
