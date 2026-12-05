import { AlertCircle, SearchX, Sparkles } from "lucide-react";

import type { Citation, Turn } from "../api/types";
import { AmendmentBanner } from "./AmendmentBanner";
import { CitationChip } from "./CitationChip";
import { ClosestPassages } from "./ClosestPassages";
import { FeedbackButtons } from "./FeedbackButtons";
import { Spinner } from "./Spinner";

export function AnswerCard({
  turn,
  activeChunkId,
  onCitation,
}: {
  turn: Turn;
  activeChunkId?: string;
  onCitation: (citation: Citation) => void;
}) {
  return (
    <div className="card overflow-hidden">
      <div className="flex items-center gap-2 border-b border-slate-100 px-4 py-2.5">
        <span className="flex h-6 w-6 items-center justify-center rounded-md bg-brand-50 text-brand-600">
          <Sparkles size={12} />
        </span>
        <span className="text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-muted">
          Answer
        </span>
        {turn.asOn && (
          <span className="pill ml-auto border-slate-200/70 bg-slate-50/70 py-0.5 text-[10px]">
            as on {turn.asOn}
          </span>
        )}
      </div>

      <div className="px-4 py-3.5">
        {turn.amendments.length > 0 && (
          <div className="mb-3">
            <AmendmentBanner amendments={turn.amendments} />
          </div>
        )}

        {turn.notFound && (
          <div className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5">
            <div className="flex items-start gap-2.5 text-ink-soft">
              <SearchX size={16} className="mt-0.5 shrink-0 text-slate-400" />
              <p className="text-[13.5px] font-medium leading-relaxed">
                {turn.notFoundMessage ?? "I could not find this in the documents."}
              </p>
            </div>
            <ClosestPassages passages={turn.closest} onSelect={onCitation} />
          </div>
        )}

        {turn.statements.length > 0 && (
          <ol className="space-y-3">
            {turn.statements.map((statement) => (
              <li
                key={statement.index}
                className="border-l-2 border-brand-100 pl-3 text-[13.5px] leading-relaxed text-ink-soft"
              >
                <p className="whitespace-pre-wrap">{statement.text}</p>
                {statement.citations.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {statement.citations.map((citation) => (
                      <CitationChip
                        key={`${statement.index}-${citation.chunk_id}`}
                        citation={citation}
                        active={citation.chunk_id === activeChunkId}
                        onSelect={onCitation}
                      />
                    ))}
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}

        {turn.streaming && (
          <div className="mt-3 flex items-center gap-2 text-[11px] text-ink-muted">
            <Spinner className="h-3 w-3" />
            {turn.statements.length ? "Checking more passages…" : "Retrieving passages…"}
          </div>
        )}

        {turn.error && (
          <div className="mt-3 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-[13px] text-red-700">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{turn.error}</span>
          </div>
        )}
      </div>

      {(turn.done || turn.messageId) && (
        <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 bg-slate-50/40 px-4 py-2">
          {turn.done && (
            <>
              <span className="pill py-0.5 text-[10px]">{turn.done.latency_ms} ms</span>
              <span className="pill py-0.5 text-[10px]">
                {turn.done.tokens_in} in · {turn.done.tokens_out} out
              </span>
              <span className="pill py-0.5 font-mono text-[10px]">
                ${turn.done.cost_usd.toFixed(6)}
              </span>
              {turn.done.dropped_statements > 0 && (
                <span className="pill border-amber-200 bg-amber-50 py-0.5 text-[10px] text-amber-700">
                  {turn.done.dropped_statements} uncited withheld
                </span>
              )}
              {turn.done.degraded && (
                <span className="pill border-amber-200 bg-amber-50 py-0.5 text-[10px] text-amber-700">
                  degraded provider
                </span>
              )}
            </>
          )}
          <div className="ml-auto">
            <FeedbackButtons messageId={turn.messageId} />
          </div>
        </div>
      )}
    </div>
  );
}
