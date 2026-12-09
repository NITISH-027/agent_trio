import { Check } from "lucide-react";
import type { ChecklistItem } from "../types/planner";

interface ChecklistCardProps {
  items: ChecklistItem[];
  checkedTasks: Record<number, boolean>;
  onToggle: (index: number) => void;
  detailed?: boolean;
}

export function ChecklistCard({
  items,
  checkedTasks,
  onToggle,
  detailed = false,
}: ChecklistCardProps) {
  const completedCount = items.filter((_, idx) => checkedTasks[idx]).length;
  const pct = items.length > 0 ? Math.round((completedCount / items.length) * 100) : 0;

  return (
    <div className="trio-card rounded-2xl p-5">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-base font-semibold text-zinc-900">Event checklist</h2>
        <span className="text-xs font-medium text-zinc-600">
          {completedCount} of {items.length} completed
        </span>
      </div>

      <svg
        viewBox="0 0 100 3"
        preserveAspectRatio="none"
        className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-zinc-100"
        aria-label={`Checklist progress ${pct}%`}
      >
        <rect x="0" y="0" width={pct} height="3" rx="1.5" fill="#16a34a" />
      </svg>

      <div className="mt-3.5 divide-y divide-zinc-100">
        {items.map((item, idx) => {
          const isChecked = Boolean(checkedTasks[idx]);
          return (
            <button
              key={`${item.task}-${idx}`}
              type="button"
              role="checkbox"
              aria-checked={isChecked}
              onClick={() => onToggle(idx)}
              className="flex w-full items-start gap-3 py-2.5 text-left transition hover:opacity-85"
            >
              <span
                aria-hidden="true"
                className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border transition ${
                  isChecked
                    ? "border-emerald-600 bg-emerald-600 text-white"
                    : "border-zinc-400 bg-white"
                }`}
              >
                {isChecked && <Check className="h-3 w-3 stroke-[3]" />}
              </span>
              <div className="min-w-0 flex-1">
                <div
                  className={`text-xs font-medium ${
                    isChecked ? "text-zinc-500 line-through" : "text-zinc-800"
                  }`}
                >
                  {item.task}
                </div>
                {detailed && (
                  <div className="mt-1 flex items-center gap-2 text-[11px] text-zinc-500">
                    <span>{item.due_timing}</span>
                    <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-zinc-600">
                      {item.priority}
                    </span>
                  </div>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
