import { SearchX } from "lucide-react";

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
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Closest passages
      </p>
      <ul className="space-y-2">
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
              className="w-full rounded-lg border border-slate-200 bg-slate-50 p-3 text-left transition hover:border-brand-300 hover:bg-white"
            >
              <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
                <SearchX className="h-3 w-3" />
                {passage.title}
                {passage.clause_no ? ` · cl. ${passage.clause_no}` : ""} · p.{passage.page}
              </div>
              <p className="mt-1 line-clamp-2 text-sm text-slate-700">{passage.excerpt}</p>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
