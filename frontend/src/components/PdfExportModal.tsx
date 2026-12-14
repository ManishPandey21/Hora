"use client";

import { useState } from "react";
import { Download, X } from "lucide-react";
import { ALL_SECTIONS, SECTION_GROUPS, orderedSections, type SectionId } from "@/lib/specialized";
import { useT } from "@/i18n";
import type { UiKey } from "@/i18n/ui/en";

/** Pick the report sections, then download. Every section starts ticked. */
export default function PdfExportModal({
  onClose,
  onDownload,
}: {
  onClose: () => void;
  onDownload: (sections: SectionId[]) => void;
}) {
  const T = useT();
  const [chosen, setChosen] = useState<Set<SectionId>>(() => new Set(ALL_SECTIONS));
  const flip = (id: SectionId) =>
    setChosen((cur) => {
      const next = new Set(cur);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  const setGroup = (ids: readonly SectionId[], on: boolean) =>
    setChosen((cur) => {
      const next = new Set(cur);
      ids.forEach((id) => (on ? next.add(id) : next.delete(id)));
      return next;
    });

  const group = (title: UiKey, ids: readonly SectionId[], testId: string) => (
    <fieldset className="rounded-lg border border-gold-pale/70 p-3" data-testid={testId}>
      <legend className="px-1 text-xs font-semibold uppercase tracking-wide text-indigo-ink/60">{T.t(title)}</legend>
      <div className="mb-2 flex gap-3 text-xs">
        <button type="button" className="text-gold hover:underline" onClick={() => setGroup(ids, true)}>{T.t("sp.pdf.all")}</button>
        <button type="button" className="text-gold hover:underline" onClick={() => setGroup(ids, false)}>{T.t("sp.pdf.none")}</button>
      </div>
      <div className="grid gap-1.5 sm:grid-cols-2">
        {ids.map((id) => (
          <label key={id} className="flex items-center gap-2 text-sm text-indigo-ink/85">
            <input type="checkbox" checked={chosen.has(id)} onChange={() => flip(id)} data-section={id} className="accent-indigo-night" />
            {T.t(`sp.sec.${id}` as UiKey)}
          </label>
        ))}
      </div>
    </fieldset>
  );

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-indigo-night/40 p-4 no-print" role="dialog" aria-modal="true" aria-labelledby="pdf-modal-title">
      <div className="card max-h-[90vh] w-full max-w-xl space-y-4 overflow-y-auto p-5" data-testid="pdf-modal">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 id="pdf-modal-title" className="font-serif text-lg text-indigo-night">{T.t("sp.pdf.title")}</h3>
            <p className="text-xs text-indigo-ink/55">{T.t("sp.pdf.note")}</p>
          </div>
          <button onClick={onClose} className="text-indigo-ink/50 hover:text-indigo-night" aria-label={T.t("sp.pdf.cancel")}><X size={18} /></button>
        </div>
        {group("sp.pdf.core", SECTION_GROUPS.core, "pdf-core")}
        {group("sp.pdf.specialized", SECTION_GROUPS.specialized, "pdf-specialized")}
        <p className="text-[11px] text-indigo-ink/50">{T.t("sp.pdf.aiNote")}</p>
        <div className="flex justify-end gap-2">
          <button onClick={onClose} className="btn-ghost">{T.t("sp.pdf.cancel")}</button>
          <button onClick={() => onDownload(orderedSections(chosen))} className="btn-primary" data-testid="pdf-download">
            <Download size={15} /> {T.t("sp.pdf.download")}
          </button>
        </div>
      </div>
    </div>
  );
}
