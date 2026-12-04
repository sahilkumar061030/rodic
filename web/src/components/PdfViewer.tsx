import { useEffect, useMemo, useRef, useState } from "react";
import { Document as PdfDocument, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "react-pdf/dist/Page/TextLayer.css";
import { FileWarning } from "lucide-react";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

import type { BBox } from "../api/types";
import { EmptyState } from "./EmptyState";
import { Spinner } from "./Spinner";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

export interface PdfTarget {
  documentId: string;
  page: number;
  bbox?: BBox | null;
  excerpt?: string;
  title?: string;
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function normalize(value: string): string {
  return value.toLowerCase().replace(/\s+/g, " ").trim();
}

export function PdfViewer({ target, fileUrl }: { target: PdfTarget | null; fileUrl: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(680);
  const [scale, setScale] = useState(1);
  const [numPages, setNumPages] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;
    const observer = new ResizeObserver((entries) => {
      const next = entries[0]?.contentRect.width;
      if (next) setWidth(Math.max(320, Math.min(900, next - 24)));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const excerptNeedle = useMemo(
    () => normalize(target?.excerpt ?? ""),
    [target?.excerpt],
  );

  const customTextRenderer = useMemo(() => {
    return ({ str }: { str: string }) => {
      const needle = normalize(str);
      if (target?.bbox) return escapeHtml(str);
      if (needle.length < 8 || !excerptNeedle.includes(needle)) return escapeHtml(str);
      return `<mark class="hit">${escapeHtml(str)}</mark>`;
    };
  }, [excerptNeedle, target?.bbox]);

  if (!target) {
    return (
      <div ref={containerRef} className="h-full">
        <EmptyState
          icon={<FileWarning className="h-8 w-8" />}
          title="No passage selected"
          description="Click a citation on an answer to open the source page with the passage highlighted."
        />
      </div>
    );
  }

  const overlay = target.bbox;
  const rotation = overlay?.rotate ?? 0;

  return (
    <div ref={containerRef} className="h-full overflow-auto bg-slate-100 p-3">
      <div className="mb-2 flex items-center justify-between text-xs text-slate-500">
        <span className="truncate font-medium text-slate-600">{target.title}</span>
        <span>
          page {target.page}
          {numPages ? ` of ${numPages}` : ""}
        </span>
      </div>

      {error && (
        <div className="mb-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <PdfDocument
        file={fileUrl}
        onLoadSuccess={({ numPages: total }) => setNumPages(total)}
        onLoadError={(err) => setError(err?.message ?? "Could not load the PDF")}
        loading={
          <div className="flex items-center gap-2 p-6 text-sm text-slate-500">
            <Spinner /> Loading document…
          </div>
        }
        error={
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            This PDF could not be rendered. It may still be indexing.
          </div>
        }
      >
        <div className="relative inline-block bg-white shadow">
          <Page
            pageNumber={target.page}
            width={width}
            rotate={0}
            customTextRenderer={customTextRenderer}
            onLoadSuccess={(page) => {
              const viewport = page.getViewport({ scale: 1 });
              setScale(width / viewport.width);
            }}
            loading={<div className="p-8 text-sm text-slate-400">Rendering page…</div>}
          />
          {overlay && overlay.rects.length > 0 && (
            <div
              className="pointer-events-none absolute inset-0"
              style={{
                transform: rotation ? `rotate(${rotation}deg)` : undefined,
                transformOrigin: "center",
              }}
            >
              {overlay.rects.map((rect, index) => {
                const [x0, y0, x1, y1] = rect;
                return (
                  <div
                    key={index}
                    className="absolute rounded-sm border border-amber-400 bg-amber-300/35"
                    style={{
                      left: x0 * scale,
                      top: y0 * scale,
                      width: Math.max(2, (x1 - x0) * scale),
                      height: Math.max(2, (y1 - y0) * scale),
                    }}
                  />
                );
              })}
            </div>
          )}
        </div>
      </PdfDocument>
    </div>
  );
}
