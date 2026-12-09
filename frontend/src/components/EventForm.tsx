import { useState } from "react";
import { Calendar, DollarSign, Sparkles, Users } from "lucide-react";
import type { EventBriefInput } from "../types/planner";

interface EventFormProps {
  isLoading: boolean;
  onSubmit: (brief: EventBriefInput) => void;
}

const PRESETS: Array<{ label: string; values: EventBriefInput }> = [
  {
    label: "College Tech Fest",
    values: {
      event_type: "College Tech Fest",
      event_date: "2026-12-20",
      total_budget: 50000,
      guest_count: 200,
      currency: "INR",
      notes: "Coding hackathon, keynote speaker, lunch & swag kits",
    },
  },
  {
    label: "AI Workshop",
    values: {
      event_type: "Hands-on AI Workshop",
      event_date: "2026-12-22",
      total_budget: 18000,
      guest_count: 45,
      currency: "INR",
      notes: "3-hour lab, projector, high-speed Wi-Fi, coffee break",
    },
  },
  {
    label: "Birthday Party",
    values: {
      event_type: "21st Birthday Party",
      event_date: "2026-12-28",
      total_budget: 15000,
      guest_count: 30,
      currency: "INR",
      notes: "Rooftop dinner, cake, playlist, photo booth",
    },
  },
];

export function EventForm({ isLoading, onSubmit }: EventFormProps) {
  const [form, setForm] = useState<EventBriefInput>(PRESETS[0].values);

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    onSubmit(form);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl"
    >
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">Event Brief</h2>
        <span className="text-xs text-slate-400">Quick presets</span>
      </div>

      <div className="mb-4 flex flex-wrap gap-2">
        {PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => setForm(preset.values)}
            className="rounded-full border border-slate-700 bg-slate-800/80 px-3 py-1 text-xs font-medium text-slate-200 transition hover:border-amber-400/60 hover:text-amber-300"
          >
            {preset.label}
          </button>
        ))}
      </div>

      <div className="space-y-3.5">
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Event Type
          </label>
          <input
            type="text"
            required
            minLength={2}
            value={form.event_type}
            onChange={(e) => setForm({ ...form, event_type: e.target.value })}
            placeholder="e.g., College Fest, Workshop, Birthday"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-300">
              <Calendar className="h-3.5 w-3.5 text-amber-400" /> Date
            </label>
            <input
              type="date"
              required
              value={form.event_date}
              onChange={(e) => setForm({ ...form, event_date: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-300">
              <Users className="h-3.5 w-3.5 text-amber-400" /> Guests
            </label>
            <input
              type="number"
              required
              min={1}
              max={1000000}
              value={form.guest_count}
              onChange={(e) =>
                setForm({ ...form, guest_count: Number(e.target.value) })
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div className="col-span-2">
            <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-300">
              <DollarSign className="h-3.5 w-3.5 text-amber-400" /> Total Budget
            </label>
            <input
              type="number"
              required
              min={1}
              step="any"
              value={form.total_budget}
              onChange={(e) =>
                setForm({ ...form, total_budget: Number(e.target.value) })
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Currency
            </label>
            <select
              value={form.currency}
              onChange={(e) => setForm({ ...form, currency: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
            >
              <option value="INR">INR (₹)</option>
              <option value="USD">USD ($)</option>
              <option value="EUR">EUR (€)</option>
            </select>
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Constraints / Notes
          </label>
          <textarea
            rows={2}
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            placeholder="Optional venue, theme, or dietary notes..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-amber-400 focus:outline-none"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-rose-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-lg transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
      >
        <Sparkles className="h-4 w-4" />
        {isLoading ? "Agents Collaborating..." : "Launch Agent Trio"}
      </button>
    </form>
  );
}
