import type { ReactNode } from "react";
import clsx from "clsx";
import { AlertTriangle, CheckCircle2, Clock, Loader2 } from "lucide-react";

const CONFIG: Record<
  string,
  { label?: string; className: string; icon: ReactNode | null }
> = {
  queued: {
    className: "bg-slate-100 text-slate-600 ring-slate-200/80",
    icon: <Clock size={11} strokeWidth={2.25} />,
  },
  processing: {
    className: "bg-amber-50 text-amber-700 ring-amber-200/80",
    icon: <Loader2 size={11} strokeWidth={2.25} className="animate-spin" />,
  },
  ready: {
    className: "bg-emerald-50 text-emerald-700 ring-emerald-200/80",
    icon: <CheckCircle2 size={11} strokeWidth={2.25} />,
  },
  failed: {
    className: "bg-red-50 text-red-700 ring-red-200/80",
    icon: <AlertTriangle size={11} strokeWidth={2.25} />,
  },
};

export function StatusBadge({
  status,
  reason,
}: {
  status: string;
  reason?: string | null;
}) {
  const config = CONFIG[status] ?? CONFIG.queued;
  return (
    <span
      title={reason ?? undefined}
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 ring-inset",
        config.className,
      )}
    >
      {config.icon}
      <span className="capitalize">{status}</span>
      {reason && <span className="sr-only">{reason}</span>}
    </span>
  );
}
