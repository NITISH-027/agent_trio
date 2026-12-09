import { useState, type FormEvent } from "react";
import { AlertCircle, ArrowRight, Calendar, Loader2, RotateCcw } from "lucide-react";
import type { EventBriefInput } from "../types/planner";
import { currencySymbol } from "../utils/currency";
import { BrandLogo } from "./BrandMark";

interface EventFormProps {
  isLoading: boolean;
  error: string | null;
  isDemoMode?: boolean;
  onSubmit: (brief: EventBriefInput) => void;
  onRetry: () => void;
}

const EVENT_PRESETS = ["College Fest", "Workshop", "Birthday"] as const;

export function EventForm({
  isLoading,
  error,
  isDemoMode = false,
  onSubmit,
  onRetry,
}: EventFormProps) {
  const [selectedPreset, setSelectedPreset] = useState<string>("College Fest");
  const [customEvent, setCustomEvent] = useState("");
  const [eventDate, setEventDate] = useState("2026-12-20");
  const [totalBudget, setTotalBudget] = useState("50000");
  const [guestCount, setGuestCount] = useState("250");
  const [currency, setCurrency] = useState("INR");
  const [notes, setNotes] = useState("");

  const isCustom = selectedPreset === "Custom";
  const resolvedEventType = isCustom
    ? customEvent.trim() || "Custom Event"
    : selectedPreset;

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit({
      event_type: resolvedEventType,
      event_date: eventDate,
      total_budget: Number(totalBudget),
      guest_count: Number(guestCount),
      currency,
      notes,
    });
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4 py-10 sm:px-6">
      <div className="mb-8 flex flex-col items-center text-center">
        <BrandLogo size="md" />
        <h1 className="mt-5 text-3xl font-semibold tracking-tight text-zinc-900 sm:text-[2.5rem] sm:leading-tight">
          Plan events with a team of AI agents
        </h1>
        <p className="mt-2.5 text-sm text-zinc-600 sm:text-base">
          Mastermind plans. Workhorse builds. Devil&apos;s Advocate checks.
        </p>
        {isDemoMode && (
          <p className="mt-2 rounded-full border border-amber-300 bg-amber-50 px-3.5 py-1 text-xs font-medium text-amber-900">
            Demo mode: GEMINI_API_KEY is not set; using offline fallback planner.
          </p>
        )}
      </div>

      <form
        onSubmit={handleSubmit}
        className="trio-card w-full max-w-[560px] rounded-3xl p-6 sm:p-8"
      >
        <fieldset>
          <legend className="block text-[11px] font-semibold tracking-wider text-zinc-600 uppercase">
            What are we planning?
          </legend>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {[...EVENT_PRESETS, "Custom"].map((preset) => {
              const active = selectedPreset === preset;
              return (
                <button
                  key={preset}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setSelectedPreset(preset)}
                  className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
                    active
                      ? "bg-zinc-900 text-white shadow-xs"
                      : "border border-zinc-200 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50"
                  }`}
                >
                  {preset}
                </button>
              );
            })}
          </div>
          {isCustom && (
            <input
              type="text"
              aria-label="Custom event type"
              value={customEvent}
              onChange={(e) => setCustomEvent(e.target.value)}
              placeholder="e.g. Product Launch, Annual Meetup"
              required
              className="trio-input mt-2.5"
            />
          )}
        </fieldset>

        <div className="mt-5 grid grid-cols-1 gap-3.5 sm:grid-cols-3">
          <label className="block">
            <span className="mb-1.5 block text-[11px] font-semibold tracking-wider text-zinc-600 uppercase">
              Date
            </span>
            <div className="relative flex items-center">
              <Calendar
                aria-hidden="true"
                className="pointer-events-none absolute left-3 h-3.5 w-3.5 text-zinc-500"
              />
              <input
                type="date"
                value={eventDate}
                onChange={(e) => setEventDate(e.target.value)}
                required
                className="trio-input pl-9"
              />
            </div>
          </label>

          <label className="block">
            <span className="mb-1.5 block text-[11px] font-semibold tracking-wider text-zinc-600 uppercase">
              Guests
            </span>
            <input
              type="number"
              min={1}
              max={100000}
              value={guestCount}
              onChange={(e) => setGuestCount(e.target.value)}
              placeholder="e.g. 250 guests"
              required
              className="trio-input"
            />
          </label>

          <label className="block">
            <span className="mb-1.5 flex items-center justify-between text-[11px] font-semibold tracking-wider text-zinc-600 uppercase">
              <span>Budget</span>
              <select
                aria-label="Currency"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="rounded bg-transparent text-[11px] font-semibold text-zinc-700 focus:outline-none"
              >
                <option value="INR">INR</option>
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
              </select>
            </span>
            <div className="relative flex items-center">
              <span
                aria-hidden="true"
                className="pointer-events-none absolute left-3 text-xs font-medium text-zinc-500"
              >
                {currencySymbol(currency)}
              </span>
              <input
                type="number"
                min={1}
                step="any"
                value={totalBudget}
                onChange={(e) => setTotalBudget(e.target.value)}
                placeholder="e.g. 50,000"
                required
                className="trio-input pl-7"
              />
            </div>
          </label>
        </div>

        <label className="mt-5 block">
          <span className="mb-1.5 block text-[11px] font-semibold tracking-wider text-zinc-600 uppercase">
            Anything else we should know?
          </span>
          <textarea
            rows={3}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Tell your agents about the theme, venue, preferences, or special requirements..."
            className="trio-input resize-none"
          />
        </label>

        {error && (
          <div
            role="alert"
            className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800"
          >
            <span className="inline-flex items-center gap-1.5">
              <AlertCircle aria-hidden="true" className="h-4 w-4 shrink-0" />
              {error}
            </span>
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-1 font-medium text-rose-800 shadow-xs ring-1 ring-rose-200 hover:bg-rose-100"
            >
              <RotateCcw aria-hidden="true" className="h-3 w-3" />
              Retry
            </button>
          </div>
        )}

        <div className="mt-6 flex justify-center">
          <button
            type="submit"
            disabled={isLoading}
            className="inline-flex items-center gap-2 rounded-full bg-zinc-900 px-8 py-3 text-sm font-medium text-white shadow-sm transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoading ? (
              <>
                <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                Launching...
              </>
            ) : (
              <>
                Launch the trio
                <ArrowRight aria-hidden="true" className="h-4 w-4" />
              </>
            )}
          </button>
        </div>
      </form>
    </main>
  );
}
