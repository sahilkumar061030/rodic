import { useState } from "react";
import { Check, ThumbsDown, ThumbsUp } from "lucide-react";

import { api } from "../api/client";

export function FeedbackButtons({ messageId }: { messageId?: string }) {
  const [sent, setSent] = useState<"up" | "down" | null>(null);
  const [commenting, setCommenting] = useState(false);
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);

  if (!messageId) return null;

  async function send(rating: "up" | "down", text?: string) {
    setError(null);
    try {
      await api.feedback(messageId!, rating, text);
      setSent(rating);
      setCommenting(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save feedback");
    }
  }

  const base =
    "flex h-7 w-7 items-center justify-center rounded-lg border transition disabled:opacity-40";

  return (
    <div className="flex flex-wrap items-center justify-end gap-1.5">
      {sent ? (
        <span className="flex items-center gap-1 text-[11px] font-medium text-emerald-600">
          <Check size={12} /> Recorded as {sent === "up" ? "helpful" : "not helpful"}
        </span>
      ) : (
        <>
          <button
            type="button"
            aria-label="Helpful"
            title="Helpful"
            onClick={() => send("up")}
            className={
              base +
              " border-slate-200 bg-white text-slate-500 hover:border-emerald-300 hover:text-emerald-600"
            }
          >
            <ThumbsUp size={13} />
          </button>
          <button
            type="button"
            aria-label="Not helpful"
            title="Not helpful"
            onClick={() => setCommenting((value) => !value)}
            className={
              base +
              " border-slate-200 bg-white text-slate-500 hover:border-red-300 hover:text-red-600"
            }
          >
            <ThumbsDown size={13} />
          </button>
        </>
      )}

      {error && <span className="text-[11px] text-red-600">{error}</span>}

      {commenting && sent === null && (
        <div className="mt-1 w-full">
          <textarea
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            rows={2}
            placeholder="What was wrong with this answer?"
            className="input text-xs"
          />
          <div className="mt-1 flex gap-2">
            <button className="btn-primary px-2.5 py-1 text-xs" onClick={() => send("down", comment)}>
              Send
            </button>
            <button
              className="btn-ghost px-2.5 py-1 text-xs"
              onClick={() => setCommenting(false)}
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
