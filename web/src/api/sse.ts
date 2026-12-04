export interface SSEEvent {
  event: string;
  data: any;
}

/**
 * Minimal SSE reader. EventSource cannot send an Authorization header, so the
 * chat stream is a POST with fetch and this parser.
 */
export async function* readSSE(response: Response): AsyncGenerator<SSEEvent> {
  if (!response.body) return;
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const raw = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      const parsed = parseBlock(raw);
      if (parsed) yield parsed;
      boundary = buffer.indexOf("\n\n");
    }
  }

  const tail = parseBlock(buffer.trim());
  if (tail) yield tail;
}

function parseBlock(raw: string): SSEEvent | null {
  if (!raw.trim()) return null;
  let event = "message";
  const dataLines: string[] = [];
  for (const line of raw.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trimStart());
  }
  if (!dataLines.length) return null;
  const payload = dataLines.join("\n");
  try {
    return { event, data: JSON.parse(payload) };
  } catch {
    return { event, data: payload };
  }
}
