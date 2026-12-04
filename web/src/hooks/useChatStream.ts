import { useCallback, useRef, useState } from "react";

import { getToken } from "../api/client";
import { readSSE } from "../api/sse";
import type { Turn } from "../api/types";

const BASE = import.meta.env.VITE_API_BASE ?? "/api";

export function useChatStream() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const conversationRef = useRef<string | undefined>(undefined);
  const abortRef = useRef<AbortController | null>(null);

  const patch = useCallback((id: string, update: (turn: Turn) => Turn) => {
    setTurns((current) => current.map((turn) => (turn.id === id ? update(turn) : turn)));
  }, []);

  const stop = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    conversationRef.current = undefined;
    setTurns([]);
  }, []);

  const ask = useCallback(
    async (question: string, asOn?: string) => {
      const id = `turn-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
      const turn: Turn = {
        id,
        question,
        statements: [],
        amendments: [],
        closest: [],
        notFound: false,
        streaming: true,
        asOn,
      };
      setTurns((current) => [...current, turn]);
      setBusy(true);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const response = await fetch(`${BASE}/chat/stream`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${getToken() ?? ""}`,
          },
          body: JSON.stringify({
            question,
            as_on: asOn || null,
            conversation_id: conversationRef.current ?? null,
          }),
          signal: controller.signal,
        });

        if (!response.ok) {
          const body = await response.json().catch(() => null);
          throw new Error(body?.message ?? `Chat failed (${response.status})`);
        }

        for await (const { event, data } of readSSE(response)) {
          if (event === "meta") {
            conversationRef.current = data.conversation_id;
            patch(id, (t) => ({
              ...t,
              conversationId: data.conversation_id,
              messageId: data.message_id,
              asOn: data.as_on,
            }));
          } else if (event === "statement") {
            patch(id, (t) => ({ ...t, statements: [...t.statements, data] }));
          } else if (event === "amendment") {
            patch(id, (t) => ({ ...t, amendments: [...t.amendments, data] }));
          } else if (event === "not_found") {
            patch(id, (t) => ({
              ...t,
              notFound: true,
              notFoundMessage: data.message,
              closest: data.closest ?? [],
            }));
          } else if (event === "done") {
            patch(id, (t) => ({ ...t, done: data, streaming: false }));
          } else if (event === "error") {
            patch(id, (t) => ({
              ...t,
              error: data.message ?? "Something went wrong",
              streaming: false,
            }));
          }
        }
        patch(id, (t) => (t.streaming ? { ...t, streaming: false } : t));
      } catch (error) {
        const aborted = error instanceof DOMException && error.name === "AbortError";
        patch(id, (t) => ({
          ...t,
          streaming: false,
          error: aborted ? undefined : error instanceof Error ? error.message : "Chat failed",
        }));
      } finally {
        setBusy(false);
        abortRef.current = null;
      }
    },
    [patch],
  );

  return { turns, busy, ask, stop, reset, conversationId: conversationRef.current };
}
