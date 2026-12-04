import { useEffect, useMemo, useRef, useState } from "react";
import { CornerDownLeft, MessageSquarePlus, Send, Square } from "lucide-react";

import { pdfUrl } from "../api/client";
import type { Citation } from "../api/types";
import { AnswerCard } from "../components/AnswerCard";
import { AsOnPicker } from "../components/AsOnPicker";
import { EmptyState } from "../components/EmptyState";
import { PdfViewer, type PdfTarget } from "../components/PdfViewer";
import { useAuth } from "../hooks/useAuth";
import { useChatStream } from "../hooks/useChatStream";

const SUGGESTIONS = [
  "What does clause 13.3 say?",
  "What compaction is required for the DBM layer?",
  "What is the minimum test frequency for DBM density?",
  "What is the joint spacing for the DBM layer in Package 2?",
];

export function ChatPage() {
  const { user } = useAuth();
  const { turns, busy, ask, stop, reset } = useChatStream();
  const [question, setQuestion] = useState("");
  const [asOn, setAsOn] = useState("");
  const [target, setTarget] = useState<PdfTarget | null>(null);
  const [activeChunk, setActiveChunk] = useState<string | undefined>();
  const scroller = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [turns]);

  const fileUrl = useMemo(
    () => (target ? pdfUrl(target.documentId) : ""),
    [target],
  );

  function submit(text?: string) {
    const value = (text ?? question).trim();
    if (!value || busy) return;
    void ask(value, asOn || undefined);
    setQuestion("");
  }

  function onCitation(citation: Citation) {
    setTarget({
      documentId: citation.document_id,
      page: citation.page,
      bbox: citation.bbox ?? null,
      excerpt: citation.excerpt,
      title: citation.title,
    });
    setActiveChunk(citation.chunk_id);
  }

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col lg:flex-row">
      <section className="flex min-h-0 flex-1 flex-col border-r border-slate-200">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-800">
              Ask the project documents
            </h2>
            <p className="text-xs text-slate-500">
              {user?.role === "engineer"
                ? `Scoped to your packages: ${user.packages.join(", ") || "none"} + shared documents`
                : "All documents visible to your role"}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <AsOnPicker value={asOn} onChange={setAsOn} onReset={() => setAsOn("")} />
            <button className="btn-ghost" onClick={reset} title="New conversation">
              <MessageSquarePlus className="h-4 w-4" />
              New
            </button>
          </div>
        </header>

        <div ref={scroller} className="min-h-0 flex-1 space-y-5 overflow-y-auto px-4 py-4">
          {turns.length === 0 && (
            <EmptyState
              icon={<CornerDownLeft className="h-8 w-8" />}
              title="Every answer cites the document and page it came from"
              description="Try a clause lookup, an amended rule, a table value or a question about your package. If it is not in the documents, the assistant says so."
              action={
                <div className="mt-3 flex flex-wrap justify-center gap-2">
                  {SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion}
                      className="rounded-full border border-slate-200 px-3 py-1.5 text-xs text-slate-600 hover:border-brand-300 hover:bg-brand-50"
                      onClick={() => submit(suggestion)}
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              }
            />
          )}

          {turns.map((turn) => (
            <div key={turn.id} className="space-y-3">
              <div className="flex justify-end">
                <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-brand-600 px-4 py-2.5 text-sm text-white shadow-sm">
                  {turn.question}
                </div>
              </div>
              <AnswerCard
                turn={turn}
                activeChunkId={activeChunk}
                onCitation={onCitation}
              />
            </div>
          ))}
        </div>

        <footer className="border-t border-slate-200 bg-white p-3">
          <div className="flex items-end gap-2">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  submit();
                }
              }}
              rows={2}
              placeholder="Ask about a clause, a table value, a test frequency…"
              className="input resize-none"
            />
            {busy ? (
              <button className="btn-ghost" onClick={stop} aria-label="Stop">
                <Square className="h-4 w-4" />
              </button>
            ) : (
              <button
                className="btn-primary"
                onClick={() => submit()}
                disabled={!question.trim()}
                aria-label="Send"
              >
                <Send className="h-4 w-4" />
              </button>
            )}
          </div>
        </footer>
      </section>

      <section className="hidden min-h-0 flex-1 lg:block">
        <PdfViewer target={target} fileUrl={fileUrl} />
      </section>
    </div>
  );
}
