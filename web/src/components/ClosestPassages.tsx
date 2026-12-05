import { FileSearch } from "lucide-react";

import type { Citation, Passage } from "../api/types";

export function ClosestPassages({
  passages,
  onSelect,
}: {
  passages: Passage[];
  onSelect: (citation: Citation) => void;
}) {
  if (!passages.length) return null;
  return (
    <div className="mt-3">
      <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-muted">
        Closest passages
      </p>
      <ul className="space-y-1.5">
        {passages.map((passage) => (
          <li key={passage.chunk_id}>
            <button
              type="button"
              onClick={() =>
                onSelect({
                  chunk_id: passage.chunk_id,
                  document_id: passage.document_id,
                  title: passage.title,
                  page: passage.page,
                  clause_no: passage.clause_no,
                  excerpt: passage.excerpt,
                  bbox: passage.bbox ?? null,
                })
              }
              className="group w-full rounded-xl border border-slate-200/80 bg-white p-2.5 text-left transition hover:border-brand-200 hover:shadow-card"
            >
              <div className="flex items-center gap-1.5 text-[11px] font-medium text-ink-muted">
                <FileSearch size={11} className="text-slate-400 group-hover:text-brand-500" />
                <span className="truncate">
                  {passage.title}
                  {passage.clause_no ? ` · cl. ${passage.clause_no}` : ""} · p.{passage.page}
                </span>
              </div>
              <p className="mt-1 line-clamp-2 text-[12.5px] leading-relaxed text-ink-soft">
                {passage.excerpt}
              </p>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
