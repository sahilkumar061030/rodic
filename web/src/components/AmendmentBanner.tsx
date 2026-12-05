import { GitBranch } from "lucide-react";

import type { Amendment } from "../api/types";

export function AmendmentBanner({ amendments }: { amendments: Amendment[] }) {
  if (!amendments.length) return null;
  return (
    <div className="rounded-xl border border-amber-200/80 bg-gradient-to-br from-amber-50 to-orange-50/60 p-3">
      <div className="flex items-center gap-1.5 text-amber-700">
        <GitBranch size={13} />
        <span className="text-[10px] font-semibold uppercase tracking-[0.14em]">
          Latest rule in force
        </span>
      </div>
      <ul className="mt-2 space-y-2.5">
        {amendments.map((amendment, index) => (
          <li key={`${amendment.circular_title}-${index}`} className="text-[12.5px] text-amber-900">
            <div className="leading-relaxed">
              <span className="font-semibold">Clause {amendment.target_clause_no}</span> amended by{" "}
              <span className="font-semibold">{amendment.circular_title}</span>, effective{" "}
              {amendment.effective_date}.
            </div>
            {amendment.old_text && amendment.new_text && (
              <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11px]">
                <span className="rounded-md bg-white/80 px-1.5 py-0.5 text-amber-700 line-through decoration-amber-400/70">
                  {amendment.old_text}
                </span>
                <span aria-hidden className="text-amber-500">
                  →
                </span>
                <span className="rounded-md bg-white px-1.5 py-0.5 font-medium text-amber-900 ring-1 ring-amber-200">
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
