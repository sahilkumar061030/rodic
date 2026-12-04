import { useState } from "react";
import { ThumbsDown, ThumbsUp } from "lucide-react";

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

  return (
    <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
      <button
        type="button"
        aria-label="Helpful"
        onClick={() => send("up")}
        disabled={sent !== null}
        className={
          "btn-ghost px-2 py-1 " + (sent === "up" ? "border-emerald-300 text-emerald-700" : "")
        }
      >
        <ThumbsUp className="h-3.5 w-3.5" />
      </button>
      <button
        type="button"
        aria-label="Not helpful"
        onClick={() => setCommenting((value) => !value)}
        disabled={sent !== null}
        className={
          "btn-ghost px-2 py-1 " + (sent === "down" ? "border-red-300 text-red-700" : "")
        }
      >
        <ThumbsDown className="h-3.5 w-3.5" />
      </button>

      {sent && <span>Thanks — recorded as “{sent}”.</span>}
      {error && <span className="text-red-600">{error}</span>}

      {commenting && sent === null && (
        <div className="mt-1 w-full">
          <textarea
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            rows={2}
            placeholder="What was wrong with this answer?"
            className="input"
          />
          <div className="mt-1 flex gap-2">
            <button className="btn-primary px-2.5 py-1" onClick={() => send("down", comment)}>
              Send
            </button>
            <button className="btn-ghost px-2.5 py-1" onClick={() => setCommenting(false)}>
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
