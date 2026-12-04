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
    <div className="space-y-3">
      <div className="card p-4">
        <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
          <Sparkles className="h-3.5 w-3.5" />
          Answer
          {turn.asOn && <span className="font-normal normal-case">· as on {turn.asOn}</span>}
        </div>

        {turn.amendments.length > 0 && <AmendmentBanner amendments={turn.amendments} />}

        {turn.notFound && (
          <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="flex items-center gap-2 text-slate-700">
              <SearchX className="h-4 w-4" />
              <p className="text-sm font-medium">
                {turn.notFoundMessage ?? "I could not find this in the documents."}
              </p>
            </div>
            <ClosestPassages passages={turn.closest} onSelect={onCitation} />
          </div>
        )}

        {turn.statements.length > 0 && (
          <ol className="mt-3 space-y-3">
            {turn.statements.map((statement) => (
              <li key={statement.index} className="text-sm leading-relaxed text-slate-800">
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
          <div className="mt-3 flex items-center gap-2 text-xs text-slate-400">
            <Spinner className="h-3 w-3" /> {turn.statements.length ? "Checking more passages…" : "Retrieving passages…"}
          </div>
        )}

        {turn.error && (
          <div className="mt-3 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{turn.error}</span>
          </div>
        )}

        {turn.done && (
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-slate-100 pt-2 text-[11px] text-slate-400">
            <span>{turn.done.latency_ms} ms</span>
            <span>
              {turn.done.tokens_in} in / {turn.done.tokens_out} out
            </span>
            <span>${turn.done.cost_usd.toFixed(6)}</span>
            {turn.done.dropped_statements > 0 && (
              <span className="text-amber-600">
                {turn.done.dropped_statements} uncited statement
                {turn.done.dropped_statements > 1 ? "s" : ""} withheld
              </span>
            )}
            {turn.done.degraded && <span className="text-amber-600">degraded provider</span>}
          </div>
        )}

        <FeedbackButtons messageId={turn.messageId} />
      </div>
    </div>
  );
}
