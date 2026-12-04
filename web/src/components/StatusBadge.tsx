import clsx from "clsx";

const STYLES: Record<string, string> = {
  queued: "bg-slate-100 text-slate-700 border-slate-200",
  processing: "bg-amber-50 text-amber-700 border-amber-200",
  ready: "bg-emerald-50 text-emerald-700 border-emerald-200",
  failed: "bg-red-50 text-red-700 border-red-200",
};

export function StatusBadge({
  status,
  reason,
}: {
  status: string;
  reason?: string | null;
}) {
  return (
    <span
      title={reason ?? undefined}
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        STYLES[status] ?? STYLES.queued,
      )}
    >
      {status === "processing" && (
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />
      )}
      {status}
      {reason && <span className="sr-only">{reason}</span>}
    </span>
  );
}
