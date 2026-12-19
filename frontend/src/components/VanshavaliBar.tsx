"use client";

import { ArrowLeft, Heart } from "lucide-react";
import { useT } from "@/i18n";
import { vanshavaliLinks } from "@/lib/site";

/**
 * Thin bar above the app when Hora is served as part of Vanshavali (NEXT_PUBLIC_VANSHAVALI_URL):
 * a link back to Vanshavali and a Donate button that opens Vanshavali's support section. Both are
 * plain links in the same tab; no birth details or any other data from Hora go with them. Without
 * the setting nothing is rendered and Hora stands alone.
 */
export default function VanshavaliBar() {
  const T = useT();
  const links = vanshavaliLinks();
  if (!links) return null;
  return (
    <nav
      aria-label={T.t("common.vanshavali.nav")}
      className="no-print border-b border-gold/30 bg-indigo-night text-ivory-100"
    >
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-2 md:px-6">
        <a
          href={links.home}
          className="inline-flex items-center gap-1.5 rounded text-sm font-medium text-ivory-100/90 transition-colors hover:text-gold-pale focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold-soft"
        >
          <ArrowLeft size={15} aria-hidden />
          {T.t("common.vanshavali.back")}
        </a>
        <a
          href={links.donate}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-gradient-to-b from-[#f7d57a] to-[#e3a93a] px-4 py-1.5 text-sm font-semibold text-indigo-night shadow-sm transition hover:from-[#fbe09a] hover:to-[#eab54d] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold-soft"
        >
          <Heart size={14} className="fill-indigo-night" aria-hidden />
          {T.t("common.vanshavali.donate")}
        </a>
      </div>
    </nav>
  );
}
