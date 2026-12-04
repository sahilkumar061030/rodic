import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MessageSquareOff, ThumbsDown, ThumbsUp } from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { ErrorState } from "../components/ErrorState";
import { Spinner } from "../components/Spinner";

export function AdminFeedbackPage() {
  const [rating, setRating] = useState("");
  const [since, setSince] = useState("");

  const feedback = useQuery({
    queryKey: ["admin-feedback", rating, since],
    queryFn: () => api.adminFeedback({ rating: rating || undefined, since: since || undefined }),
  });

  const metrics = useQuery({ queryKey: ["metrics"], queryFn: () => api.metrics() });

  return (
    <div className="mx-auto max-w-6xl px-4 py-6">
      <h1 className="text-lg font-semibold text-slate-900">Feedback</h1>
      <p className="mb-4 text-sm text-slate-500">
        What users said about the answers, and how the assistant is behaving.
      </p>

      <div className="mb-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Answers" value={metrics.data?.answers ?? "—"} />
        <Stat
          label="Avg latency"
          value={metrics.data ? `${metrics.data.avg_latency_ms} ms` : "—"}
        />
        <Stat
          label="Thumbs up / down"
          value={
            metrics.data ? `${metrics.data.feedback.up} / ${metrics.data.feedback.down}` : "—"
          }
        />
        <Stat
          label="Withheld statements"
          value={metrics.data?.dropped_statements ?? "—"}
          hint="Statements the validator refused to show"
        />
      </div>

      <div className="mb-3 flex flex-wrap items-end gap-3">
        <div>
          <label className="label" htmlFor="rating">
            Rating
          </label>
          <select
            id="rating"
            className="input"
            value={rating}
            onChange={(event) => setRating(event.target.value)}
          >
            <option value="">All</option>
            <option value="up">Up</option>
            <option value="down">Down</option>
          </select>
        </div>
        <div>
          <label className="label" htmlFor="since">
            Since
          </label>
          <input
            id="since"
            type="date"
            className="input"
            value={since}
            onChange={(event) => setSince(event.target.value)}
          />
        </div>
      </div>

      <div className="card divide-y divide-slate-100">
        {feedback.isPending && (
          <div className="flex items-center gap-2 p-6 text-sm text-slate-500">
            <Spinner /> Loading feedback…
          </div>
        )}
        {feedback.isError && (
          <div className="p-4">
            <ErrorState
              message={(feedback.error as Error).message}
              onRetry={() => feedback.refetch()}
            />
          </div>
        )}
        {feedback.isSuccess && feedback.data.length === 0 && (
          <div className="p-4">
            <EmptyState
              icon={<MessageSquareOff className="h-8 w-8" />}
              title="No feedback yet"
              description="Thumbs up or down on an answer in the chat to record feedback here."
            />
          </div>
        )}
        {feedback.data?.map((row) => (
          <div key={row.id} className="flex gap-3 p-4">
            <div
              className={
                "mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full " +
                (row.rating === "up"
                  ? "bg-emerald-50 text-emerald-600"
                  : "bg-red-50 text-red-600")
              }
            >
              {row.rating === "up" ? (
                <ThumbsUp className="h-3.5 w-3.5" />
              ) : (
                <ThumbsDown className="h-3.5 w-3.5" />
              )}
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                <span className="font-medium text-slate-700">{row.user_name}</span>
                <span>{row.user_email}</span>
                <span>·</span>
                <span>{new Date(row.created_at).toLocaleString()}</span>
              </div>
              {row.comment && <p className="mt-1 text-sm text-slate-800">{row.comment}</p>}
              <p className="mt-1 line-clamp-2 text-xs text-slate-400">{row.answer_preview}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="card p-4" title={hint}>
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">{label}</p>
      <p className="mt-1 text-xl font-semibold text-slate-900">{value}</p>
    </div>
  );
}
