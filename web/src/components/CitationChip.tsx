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
      title={`${citation.excerpt}`}
      className={
        "inline-flex max-w-full items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition " +
        (active
          ? "border-brand-500 bg-brand-50 text-brand-700"
          : "border-slate-200 bg-white text-slate-600 hover:border-brand-300 hover:bg-brand-50/60")
      }
    >
      <FileText className="h-3 w-3 shrink-0" />
      <span className="truncate">{label}</span>
    </button>
  );
}
