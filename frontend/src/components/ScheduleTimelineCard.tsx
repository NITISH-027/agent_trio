import { Calendar } from "lucide-react";
import type { ScheduleItem } from "../types/planner";

interface ScheduleTimelineCardProps {
  schedule: ScheduleItem[];
}

const TIMELINE_ACCENTS = [
  { dot: "bg-orange-400", pill: "bg-orange-50 text-orange-800" },
  { dot: "bg-zinc-500", pill: "bg-zinc-100 text-zinc-800" },
  { dot: "bg-violet-400", pill: "bg-violet-50 text-violet-800" },
  { dot: "bg-emerald-500", pill: "bg-emerald-50 text-emerald-800" },
] as const;

export function ScheduleTimelineCard({ schedule }: ScheduleTimelineCardProps) {
  const timeSpan =
    schedule.length > 0
      ? `${schedule[0].start_time} – ${schedule[schedule.length - 1].end_time}`
      : "Full day";

  return (
    <div className="trio-card rounded-2xl p-5 sm:p-6">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-zinc-900">
            Event schedule
          </h2>
          <p className="text-xs text-zinc-500">Your approved event timeline</p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-700">
          <Calendar className="h-3.5 w-3.5 text-zinc-400" />
          {timeSpan}
        </span>
      </div>

      <div className="relative space-y-1">
        {schedule.map((slot, idx) => {
          const accent = TIMELINE_ACCENTS[idx % TIMELINE_ACCENTS.length];
          return (
            <div
              key={`${slot.start_time}-${idx}`}
              className="grid grid-cols-[52px_18px_1fr_auto] items-center gap-3 border-b border-zinc-100 py-3 last:border-b-0"
            >
              <span className="font-mono text-xs font-medium text-zinc-600">
                {slot.start_time}
              </span>
              <div className="relative flex justify-center">
                {idx < schedule.length - 1 && (
                  <span className="absolute top-3 bottom-[-28px] w-px bg-zinc-200" />
                )}
                <span
                  className={`relative z-10 h-2 w-2 rounded-full ${accent.dot}`}
                />
              </div>
              <div className="min-w-0">
                <div className="truncate text-sm font-medium text-zinc-900">
                  {slot.title}
                </div>
                {slot.notes && (
                  <div className="truncate text-[11px] text-zinc-600">
                    {slot.notes}
                  </div>
                )}
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-medium ${accent.pill}`}
              >
                {slot.owner}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
