import { FileText } from "lucide-react";

import type { Citation } from "../api/types";

export function CitationChip({
  citation,
  active,
  onSelect,
}: {
  citation: Citation;
  active?: boolean;
  onSelect: (citation: Citation) => void;
}) {
  const label = `${citation.title}${citation.clause_no ? ` · cl. ${citation.clause_no}` : ""}, p.${citation.page}`;
  return (
    <button
      type="button"
      onClick={() => onSelect(citation)}
      title={citation.excerpt}
      className={
        "inline-flex max-w-full items-center gap-1.5 rounded-lg border px-2 py-1 text-[11px] font-medium transition " +
        (active
          ? "border-brand-300 bg-brand-50 text-brand-700 shadow-[0_0_0_3px_rgba(63,98,242,0.08)]"
          : "border-slate-200/80 bg-white text-ink-muted hover:border-brand-200 hover:bg-brand-50/50 hover:text-brand-700")
      }
    >
      <FileText size={11} className="shrink-0 opacity-70" />
      <span className="truncate">{label}</span>
    </button>
  );
}
