import { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowUpRight,
  CalendarClock,
  CornerDownLeft,
  Layers,
  Plus,
  Send,
  Sparkles,
  Square,
  Wand2,
} from "lucide-react";

import { pdfUrl } from "../api/client";
import type { Citation } from "../api/types";
import { AnswerCard } from "../components/AnswerCard";
import { AsOnPicker } from "../components/AsOnPicker";
import { PdfViewer, type PdfTarget } from "../components/PdfViewer";
import { useAuth } from "../hooks/useAuth";
import { useChatStream } from "../hooks/useChatStream";

const SUGGESTIONS = [
  {
    icon: <Wand2 size={15} />,
    title: "Clause lookup",
    text: "What does clause 13.3 say?",
  },
  {
    icon: <Layers size={15} />,
    title: "Amended rule",
    text: "What compaction is required for the DBM layer?",
  },
  {
    icon: <Sparkles size={15} />,
    title: "Table value",
    text: "What is the minimum test frequency for DBM density?",
  },
  {
    icon: <CalendarClock size={15} />,
    title: "Package-specific",
    text: "What is the joint spacing for the DBM layer in Package 2?",
  },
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

  const fileUrl = useMemo(() => (target ? pdfUrl(target.documentId) : ""), [target]);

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
    <div className="flex h-[calc(100vh-6.5rem)] flex-col lg:h-screen lg:flex-row">
      <section className="flex min-h-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/70 bg-white/70 px-5 py-3.5 backdrop-blur">
          <div className="min-w-0">
            <h1 className="section-title text-[15px]">Ask the project documents</h1>
            <p className="mt-0.5 text-xs text-ink-muted">
              {user?.role === "engineer"
                ? `Scoped to ${user.packages.join(", ") || "no packages"} + shared documents`
                : "All documents visible to your role"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <div className="hidden sm:block">
              <AsOnPicker value={asOn} onChange={setAsOn} onReset={() => setAsOn("")} />
            </div>
            <button
              className="btn-ghost px-2.5 py-1.5 text-xs"
              onClick={reset}
              title="New conversation"
            >
              <Plus size={14} />
              New
            </button>
          </div>
        </header>

        <div ref={scroller} className="min-h-0 flex-1 overflow-y-auto px-4 py-5 sm:px-6">
          <div className="mx-auto w-full max-w-3xl space-y-6">
            {turns.length === 0 && (
              <div className="animate-fade-up pt-4 sm:pt-10">
                <div className="flex flex-col items-center text-center">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-accent-500 text-white shadow-glow">
                    <Sparkles size={22} />
                  </div>
                  <h2 className="mt-4 text-[22px] font-semibold tracking-tight sm:text-2xl">
                    Every answer cites its source
                  </h2>
                  <p className="mt-2 max-w-lg text-sm leading-relaxed text-ink-muted">
                    Ask about a clause, a table value, a test frequency or a package-specific
                    rule. If it is not in the documents, the assistant says so instead of
                    guessing.
                  </p>
                </div>

                <div className="mt-7 grid gap-2.5 sm:grid-cols-2">
                  {SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion.text}
                      onClick={() => submit(suggestion.text)}
                      className="group card flex items-start gap-3 p-3.5 text-left transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-lift"
                    >
                      <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600 transition group-hover:bg-brand-100">
                        {suggestion.icon}
                      </span>
                      <span className="min-w-0">
                        <span className="block text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-muted">
                          {suggestion.title}
                        </span>
                        <span className="mt-0.5 block text-[13px] font-medium leading-snug text-ink">
                          {suggestion.text}
                        </span>
                      </span>
                      <ArrowUpRight
                        size={14}
                        className="ml-auto mt-1 shrink-0 text-slate-300 transition group-hover:text-brand-500"
                      />
                    </button>
                  ))}
                </div>

                <p className="mt-6 flex items-center justify-center gap-1.5 text-[11px] text-ink-muted">
                  <CornerDownLeft size={12} /> Enter to send · Shift + Enter for a new line
                </p>
              </div>
            )}

            {turns.map((turn) => (
              <div key={turn.id} className="animate-fade-up space-y-3">
                <div className="flex justify-end">
                  <div className="max-w-[85%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-[13.5px] leading-relaxed text-white shadow-card">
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
        </div>

        <footer className="border-t border-slate-200/70 bg-white/80 px-4 py-3 backdrop-blur sm:px-6">
          <div className="mx-auto w-full max-w-3xl">
            <div className="sm:hidden">
              <AsOnPicker value={asOn} onChange={setAsOn} onReset={() => setAsOn("")} />
            </div>
            <div className="mt-2 flex items-end gap-2 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-card transition focus-within:border-brand-300 focus-within:ring-4 focus-within:ring-brand-500/10 sm:mt-0">
              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    submit();
                  }
                }}
                rows={1}
                placeholder="Ask about a clause, a table value, a test frequency…"
                className="max-h-40 min-h-[42px] flex-1 resize-none bg-transparent px-3 py-2.5 text-sm text-ink outline-none placeholder:text-slate-400"
              />
              {busy ? (
                <button
                  className="mb-0.5 flex h-10 w-10 items-center justify-center rounded-xl bg-slate-100 text-ink-soft transition hover:bg-slate-200"
                  onClick={stop}
                  aria-label="Stop"
                >
                  <Square size={15} />
                </button>
              ) : (
                <button
                  className="mb-0.5 flex h-10 w-10 items-center justify-center rounded-xl text-white transition disabled:opacity-40"
                  style={{ backgroundImage: "linear-gradient(120deg,#3f62f2,#7c5cff)" }}
                  onClick={() => submit()}
                  disabled={!question.trim()}
                  aria-label="Send"
                >
                  <Send size={16} />
                </button>
              )}
            </div>
            <p className="mt-1.5 text-center text-[10.5px] text-ink-muted">
              Answers are quoted from the indexed corpus and validated against citations.
            </p>
          </div>
        </footer>
      </section>

      <section className="hidden min-h-0 flex-1 border-l border-slate-200/70 bg-white/50 lg:block">
        <PdfViewer target={target} fileUrl={fileUrl} />
      </section>
    </div>
  );
}
