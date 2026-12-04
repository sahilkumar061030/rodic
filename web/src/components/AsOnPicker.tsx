import { CalendarClock } from "lucide-react";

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
    <div className="flex items-center gap-2">
      <CalendarClock className="h-4 w-4 text-slate-400" />
      <label className="text-xs font-medium text-slate-500" htmlFor="as-on">
        As on
      </label>
      <input
        id="as-on"
        type="date"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="rounded-lg border border-slate-300 px-2 py-1 text-xs"
      />
      {value && (
        <button type="button" onClick={onReset} className="text-xs text-brand-600 hover:underline">
          today
        </button>
      )}
    </div>
  );
}
