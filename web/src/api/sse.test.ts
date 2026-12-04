import { describe, expect, it } from "vitest";

import { readSSE } from "./sse";

function streamOf(chunks: string[]): Response {
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
  return new Response(stream);
}

describe("readSSE", () => {
  it("parses events split across chunk boundaries", async () => {
    const response = streamOf(['event: meta\ndata: {"a":1}\n\n', 'event: done\ndata: {"b":2}\n\n']);
    const events = [];
    for await (const event of readSSE(response)) events.push(event);
    expect(events).toEqual([
      { event: "meta", data: { a: 1 } },
      { event: "done", data: { b: 2 } },
    ]);
  });

  it("parses a JSON payload delivered in two pieces", async () => {
    const response = streamOf(['event: statement\ndata: {"text":"hal', 'f"}\n\n']);
    const events = [];
    for await (const event of readSSE(response)) events.push(event);
    expect(events).toHaveLength(1);
    expect(events[0].data.text).toBe("half");
  });
});
