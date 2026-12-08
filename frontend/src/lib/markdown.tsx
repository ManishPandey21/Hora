// Minimal, dependency-free markdown renderer (headings, bold, lists, paragraphs).
import React from "react";

export function renderMarkdown(md: string): React.ReactNode[] {
  const lines = md.split("\n");
  const out: React.ReactNode[] = [];
  let listBuf: string[] = [];
  const flushList = (key: string) => {
    if (listBuf.length) {
      out.push(
        <ul key={key} className="my-2 list-disc space-y-1 pl-5 text-indigo-ink/80">
          {listBuf.map((li, i) => (
            <li key={i}>{inline(li)}</li>
          ))}
        </ul>,
      );
      listBuf = [];
    }
  };
  lines.forEach((raw, idx) => {
    const line = raw.trimEnd();
    if (/^###\s+/.test(line)) {
      flushList(`l${idx}`);
      out.push(
        <h4 key={idx} className="mt-5 font-serif text-base text-indigo-night first:mt-0">
          {inline(line.replace(/^###\s+/, ""))}
        </h4>,
      );
    } else if (/^##\s+/.test(line)) {
      flushList(`l${idx}`);
      out.push(
        <h3 key={idx} className="mt-6 font-serif text-lg text-indigo-night">
          {inline(line.replace(/^##\s+/, ""))}
        </h3>,
      );
    } else if (/^[-*]\s+/.test(line)) {
      listBuf.push(line.replace(/^[-*]\s+/, ""));
    } else if (line.trim() === "") {
      flushList(`l${idx}`);
    } else {
      flushList(`l${idx}`);
      out.push(
        <p key={idx} className="my-2 text-sm leading-relaxed text-indigo-ink/85">
          {inline(line)}
        </p>,
      );
    }
  });
  flushList("lend");
  return out;
}

function inline(text: string): React.ReactNode {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((p, i) =>
    /^\*\*[^*]+\*\*$/.test(p) ? (
      <strong key={i} className="font-semibold text-indigo-night">
        {p.slice(2, -2)}
      </strong>
    ) : (
      <span key={i}>{p}</span>
    ),
  );
}
