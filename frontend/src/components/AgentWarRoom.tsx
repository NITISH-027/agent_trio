import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  RotateCcw,
  Shield,
  Users,
} from "lucide-react";
import type { AgentTraceEvent, EventPlanResponse } from "../types/planner";
import { WorkspaceHeader } from "./BrandMark";
import { TraceEventRow } from "./TraceEventRow";

interface AgentWarRoomProps {
  trace: AgentTraceEvent[];
  plan: EventPlanResponse | null;
  isLoading: boolean;
  error: string | null;
  onHome: () => void;
  onRetry: () => void;
  onViewPlan?: () => void;
}

export function AgentWarRoom({
  trace,
  plan,
  isLoading,
  error,
  onHome,
  onRetry,
  onViewPlan,
}: AgentWarRoomProps) {
  const currentRound = Math.max(
    1,
    ...trace.map((item) => item.round_number).filter((n) => n > 0),
  );
  const totalIssues = trace.reduce((sum, item) => sum + item.issues.length, 0);
  const assignedCount = plan?.assignment.steps.length ?? 4;
  const isApproved = plan?.final_critique.is_approved ?? false;

  return (
    <div className="min-h-screen pb-12">
      <WorkspaceHeader
        onHome={onHome}
        rightSlot={
          <>
            {isLoading ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-white px-3 py-1 text-xs font-medium text-zinc-700">
                <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-500" />
                Agents active
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                {error ? "Stopped" : "Completed"}
              </span>
            )}
            <span className="rounded-full border border-zinc-200 bg-white px-3 py-1 text-xs font-medium text-zinc-700">
              Round {currentRound} of 2
            </span>
            {plan && onViewPlan && (
              <button
                type="button"
                onClick={onViewPlan}
                className="rounded-full bg-zinc-900 px-3.5 py-1 text-xs font-medium text-white hover:bg-zinc-800"
              >
                View Event Plan
              </button>
            )}
          </>
        }
      />

      <main className="mx-auto max-w-5xl px-4 pt-4 sm:px-6">
        <div className="mb-7">
          <h1 className="text-3xl font-semibold tracking-tight text-zinc-900">
            Agent Trio at work
          </h1>
          <p className="mt-1 text-sm text-zinc-500">
            Three agents. One shared goal. Watch your event plan come together.
          </p>
        </div>

        <div
          aria-live="polite"
          aria-atomic="false"
          className="relative space-y-4"
        >
          {trace.map((event, idx) => (
            <TraceEventRow
              key={`${event.agent}-${event.round_number}-${idx}`}
              event={event}
              assignedCount={assignedCount}
              isLast={idx === trace.length - 1}
            />
          ))}

          {isLoading && (
            <div
              role="status"
              className="grid grid-cols-1 items-center gap-3 sm:grid-cols-[180px_24px_1fr]"
            >
              <div />
              <div className="hidden justify-center sm:flex">
                <Loader2 className="h-4 w-4 animate-spin text-zinc-400" />
              </div>
              <div className="trio-card flex items-center gap-2.5 rounded-2xl px-4 py-3 text-xs font-medium text-zinc-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-violet-500" />
                Waiting for next agent update...
              </div>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="trio-card rounded-2xl border-rose-200 bg-rose-50/90 p-4 text-sm text-rose-900"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="inline-flex items-center gap-2 font-medium">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {error}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={onHome}
                    className="rounded-full border border-rose-200 bg-white px-3.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
                  >
                    Edit Brief
                  </button>
                  <button
                    type="button"
                    onClick={onRetry}
                    className="inline-flex items-center gap-1.5 rounded-full bg-zinc-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-zinc-800"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Retry
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="trio-card mt-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl px-5 py-3.5 text-xs font-medium text-zinc-700">
          <div className="flex flex-wrap items-center gap-6">
            <span className="inline-flex items-center gap-2">
              <Users className="h-4 w-4 text-zinc-400" />3 Agents
            </span>
            <span className="inline-flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-zinc-400" />
              {assignedCount} Tasks Assigned
            </span>
            <span className="inline-flex items-center gap-2">
              <Shield className="h-4 w-4 text-zinc-400" />
              {totalIssues} Risks Flagged
            </span>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1 text-xs font-semibold ${
              isApproved
                ? "bg-emerald-100 text-emerald-700"
                : isLoading
                  ? "bg-amber-100 text-amber-700"
                  : "bg-zinc-100 text-zinc-700"
            }`}
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            {isApproved
              ? "Plan Approved"
              : isLoading
                ? "Collaborating..."
                : "Review Complete"}
          </span>
        </div>
      </main>
    </div>
  );
}
