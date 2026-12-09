// Minimal, dependency-free markdown renderer for LLM readings.
// Supports: # to #### headings, paragraphs, **bold**, *italic*, `code`,
// bullet and numbered lists, GitHub-style pipe tables, > quotes and --- rules.
import React from "react";

const isTableRow = (l: string) => /^\s*\|.*\|\s*$/.test(l);
const isTableSep = (l: string) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(l);
const splitRow = (l: string) =>
  l.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());

export function renderMarkdown(md: string): React.ReactNode[] {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const out: React.ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i].trimEnd();
    const key = `b${i}`;

    // ---- table: header row followed by a separator row
    if (isTableRow(line) && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      const head = splitRow(line);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && isTableRow(lines[i])) rows.push(splitRow(lines[i++]));
      out.push(
        <div key={key} className="my-3 overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                {head.map((h, j) => (
                  <th key={j} className="border-b border-gold-pale/70 px-2.5 py-1.5 text-left font-semibold text-indigo-night">
                    {inline(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                  {head.map((_, j) => (
                    <td key={j} className="px-2.5 py-1.5 align-top text-indigo-ink/80">
                      {inline(r[j] ?? "")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      );
      continue;
    }

    // ---- lists (bullets or numbers; consecutive items of one kind)
    const ul = /^\s*[-*+]\s+/;
    const ol = /^\s*\d+[.)]\s+/;
    if (ul.test(line) || ol.test(line)) {
      const ordered = ol.test(line) && !ul.test(line);
      const re = ordered ? ol : ul;
      const items: { text: string; nested: boolean }[] = [];
      while (i < lines.length && re.test(lines[i])) {
        const l = lines[i++];
        items.push({ text: l.replace(re, ""), nested: /^\s{2,}/.test(l) });
      }
      const cls = "my-2 space-y-1 pl-5 text-sm text-indigo-ink/85";
      const lis = items.map((it, j) => (
        <li key={j} className={it.nested ? "ml-4 list-[circle]" : ""}>{inline(it.text)}</li>
      ));
      out.push(
        ordered
          ? <ol key={key} className={`${cls} list-decimal`}>{lis}</ol>
          : <ul key={key} className={`${cls} list-disc`}>{lis}</ul>,
      );
      continue;
    }

    const h = /^(#{1,4})\s+(.*)$/.exec(line);
    if (h) {
      const level = h[1].length;
      const text = inline(h[2]);
      if (level <= 2) {
        out.push(
          <h3 key={key} className="mt-7 border-b border-gold-pale/60 pb-1 font-serif text-lg text-indigo-night first:mt-0">
            {text}
          </h3>,
        );
      } else if (level === 3) {
        out.push(<h4 key={key} className="mt-5 font-serif text-base text-indigo-night first:mt-0">{text}</h4>);
      } else {
        out.push(<h5 key={key} className="mt-4 text-sm font-semibold text-indigo-night">{text}</h5>);
      }
    } else if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
      out.push(<hr key={key} className="my-5 border-gold-pale/60" />);
    } else if (/^>\s?/.test(line)) {
      out.push(
        <blockquote key={key} className="my-3 border-l-2 border-gold/60 pl-3 text-sm italic text-indigo-ink/75">
          {inline(line.replace(/^>\s?/, ""))}
        </blockquote>,
      );
    } else if (line.trim() !== "") {
      out.push(
        <p key={key} className="my-2 text-sm leading-relaxed text-indigo-ink/85">
          {inline(line)}
        </p>,
      );
    }
    i++;
  }
  return out;
}

function inline(text: string): React.ReactNode {
  // Tokens: **bold**, *italic* / _italic_, `code`.
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*|\b_[^_]+_\b)/g);
  return parts.map((p, i) => {
    if (/^\*\*[^*]+\*\*$/.test(p))
      return <strong key={i} className="font-semibold text-indigo-night">{p.slice(2, -2)}</strong>;
    if (/^`[^`]+`$/.test(p))
      return <code key={i} className="rounded bg-ivory-100 px-1 text-[0.85em]">{p.slice(1, -1)}</code>;
    if (/^\*[^*]+\*$/.test(p) || /^_[^_]+_$/.test(p))
      return <em key={i}>{p.slice(1, -1)}</em>;
    return <span key={i}>{p}</span>;
  });
}
