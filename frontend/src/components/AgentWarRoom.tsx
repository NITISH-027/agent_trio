import {
  AlertCircle,
  AlertTriangle,
  Brain,
  Calendar,
  Check,
  CheckCircle2,
  ClipboardList,
  Layers,
  Loader2,
  RotateCcw,
  Shield,
  Users,
  Wallet,
} from "lucide-react";
import type { AgentTraceEvent, EventPlanResponse } from "../types/planner";
import { WorkspaceHeader } from "./BrandMark";

interface AgentWarRoomProps {
  trace: AgentTraceEvent[];
  plan: EventPlanResponse | null;
  isLoading: boolean;
  error: string | null;
  onHome: () => void;
  onRetry: () => void;
  onViewPlan?: () => void;
}

const AGENT_META = {
  mastermind: {
    name: "Mastermind",
    role: "STRATEGIST",
    icon: Brain,
    iconBox: "bg-violet-100 text-violet-600 border-violet-200",
    dot: "bg-violet-400",
  },
  workhorse: {
    name: "Workhorse",
    role: "EXECUTOR",
    icon: Layers,
    iconBox: "bg-orange-100 text-orange-600 border-orange-200",
    dot: "bg-orange-400",
  },
  devils_advocate: {
    name: "Devil's Advocate",
    role: "REVIEWER",
    icon: Shield,
    iconBox: "bg-rose-100 text-rose-600 border-rose-200",
    dot: "bg-rose-400",
  },
  system: {
    name: "Validator",
    role: "SYSTEM",
    icon: CheckCircle2,
    iconBox: "bg-zinc-100 text-zinc-600 border-zinc-200",
    dot: "bg-zinc-400",
  },
} as const;

const STATUS_STYLE: Record<string, { label: string; badge: string }> = {
  completed: {
    label: "Planning complete",
    badge: "bg-violet-100 text-violet-700",
  },
  draft_completed: {
    label: "Draft completed",
    badge: "bg-orange-100 text-orange-700",
  },
  revised: {
    label: "Revised",
    badge: "bg-orange-100 text-orange-700",
  },
  changes_requested: {
    label: "Changes requested",
    badge: "bg-rose-100 text-rose-700",
  },
  approved: {
    label: "Approved",
    badge: "bg-emerald-100 text-emerald-700",
  },
};

function resolveBadge(event: AgentTraceEvent): { label: string; badge: string } {
  if (event.agent === "workhorse" && event.status === "completed") {
    return event.round_number > 1
      ? STATUS_STYLE.revised
      : STATUS_STYLE.draft_completed;
  }
  return (
    STATUS_STYLE[event.status] ?? {
      label: event.status.replace(/_/g, " "),
      badge: "bg-zinc-100 text-zinc-700",
    }
  );
}

function eventHeadline(event: AgentTraceEvent): string {
  if (event.agent === "mastermind") return "Planning & task breakdown";
  if (event.agent === "workhorse") {
    return event.round_number > 1
      ? "Updated schedule, budget & checklist"
      : "Drafted schedule, budget, checklist";
  }
  if (event.status === "approved") return "All identified risks resolved";
  const count = event.issues.length;
  return count > 0
    ? `${count} risk${count === 1 ? "" : "s"} found, sent back`
    : "Reviewing draft";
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

        <div className="relative space-y-4">
          {trace.map((event, idx) => {
            const meta = AGENT_META[event.agent];
            const Icon = meta.icon;
            const badge = resolveBadge(event);
            const dotClass =
              event.status === "approved" ? "bg-emerald-500" : meta.dot;

            return (
              <div
                key={`${event.agent}-${event.round_number}-${idx}`}
                className="grid grid-cols-1 items-start gap-3 sm:grid-cols-[180px_24px_1fr]"
              >
                <div className="flex items-center gap-3 pt-2">
                  <div
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border ${meta.iconBox}`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-zinc-900">
                      {meta.name}
                    </div>
                    <div className="text-[10px] font-semibold tracking-wider text-zinc-400 uppercase">
                      {event.agent === "mastermind"
                        ? `Planning · ${meta.role}`
                        : `Round ${event.round_number} · ${meta.role}`}
                    </div>
                  </div>
                </div>

                <div className="relative hidden h-full justify-center pt-5 sm:flex">
                  {idx < trace.length - 1 && (
                    <span className="absolute top-6 bottom-[-24px] w-px bg-zinc-200" />
                  )}
                  <span
                    className={`relative z-10 h-2.5 w-2.5 rounded-full ring-4 ring-white ${dotClass}`}
                  />
                </div>

                <div className="trio-card rounded-2xl p-4 sm:p-5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-zinc-900">
                        {eventHeadline(event)}
                      </h3>
                      <p className="mt-0.5 text-xs text-zinc-500">
                        {event.summary}
                      </p>
                    </div>
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-medium ${badge.badge}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  {event.agent === "mastermind" && (
                    <div className="mt-3.5 flex items-center gap-2">
                      {Array.from({ length: assignedCount }).map((_, stepIdx) => (
                        <div key={stepIdx} className="flex items-center gap-2">
                          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-violet-100 text-violet-600">
                            <Check className="h-3.5 w-3.5" />
                          </span>
                          {stepIdx < assignedCount - 1 && (
                            <span className="h-px w-5 bg-violet-200 sm:w-8" />
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {event.agent === "workhorse" && event.round_number <= 1 && (
                    <div className="mt-3.5 grid grid-cols-1 gap-2 sm:grid-cols-3">
                      {[
                        { label: "Schedule", icon: Calendar },
                        { label: "Budget", icon: Wallet },
                        { label: "Checklist", icon: ClipboardList },
                      ].map(({ label, icon: SubIcon }) => (
                        <div
                          key={label}
                          className="flex items-center justify-between rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-3 py-2 text-xs font-medium text-zinc-700"
                        >
                          <span className="inline-flex items-center gap-1.5">
                            <SubIcon className="h-3.5 w-3.5 text-zinc-500" />
                            {label}
                          </span>
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                        </div>
                      ))}
                    </div>
                  )}

                  {event.issues.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {event.issues.map((issue, issueIdx) => (
                        <span
                          key={issueIdx}
                          title={issue.description}
                          className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-1 text-[11px] font-semibold tracking-wide text-rose-700 uppercase ring-1 ring-rose-200/70"
                        >
                          <AlertTriangle className="h-3 w-3" />
                          {issue.category.replace(/_/g, " ")}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {isLoading && (
            <div className="grid grid-cols-1 items-center gap-3 sm:grid-cols-[180px_24px_1fr]">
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
            <div className="trio-card rounded-2xl border-rose-200 bg-rose-50/90 p-4 text-sm text-rose-800">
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
