import { GitBranch } from "lucide-react";

import type { Amendment } from "../api/types";

export function AmendmentBanner({ amendments }: { amendments: Amendment[] }) {
  if (!amendments.length) return null;
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
      <div className="flex items-center gap-2 text-amber-800">
        <GitBranch className="h-4 w-4" />
        <span className="text-xs font-semibold uppercase tracking-wide">
          Latest rule in force
        </span>
      </div>
      <ul className="mt-2 space-y-2">
        {amendments.map((amendment, index) => (
          <li key={`${amendment.circular_title}-${index}`} className="text-sm text-amber-900">
            <span className="font-semibold">Clause {amendment.target_clause_no}</span>{" "}
            amended by <span className="font-semibold">{amendment.circular_title}</span> from{" "}
            {amendment.effective_date}.
            {amendment.old_text && amendment.new_text && (
              <div className="mt-1 flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded bg-white/70 px-1.5 py-0.5 text-amber-700 line-through">
                  {amendment.old_text}
                </span>
                <span aria-hidden>→</span>
                <span className="rounded bg-white px-1.5 py-0.5 font-mono text-amber-900">
                  {amendment.new_text}
                </span>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
