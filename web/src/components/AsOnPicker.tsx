import { CalendarClock, X } from "lucide-react";

export function AsOnPicker({
  value,
  onChange,
  onReset,
}: {
  value: string;
  onChange: (value: string) => void;
  onReset: () => void;
}) {
  return (
    <div
      className={
        "flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 transition " +
        (value
          ? "border-brand-300 bg-brand-50/60"
          : "border-slate-200/80 bg-white hover:border-slate-300")
      }
    >
      <CalendarClock size={13} className={value ? "text-brand-600" : "text-slate-400"} />
      <label
        className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-muted"
        htmlFor="as-on"
      >
        As on
      </label>
      <input
        id="as-on"
        type="date"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-[112px] bg-transparent text-[11px] font-medium text-ink outline-none"
      />
      {value && (
        <button
          type="button"
          onClick={onReset}
          className="rounded-md p-0.5 text-brand-600 transition hover:bg-brand-100"
          title="Use today"
          aria-label="Clear as-on date"
        >
          <X size={12} />
        </button>
      )}
    </div>
  );
}
