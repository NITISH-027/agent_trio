import { AlertTriangle, Brain, CheckCircle2, Hammer, ShieldAlert } from "lucide-react";
import type { AgentTraceEvent } from "../types/planner";

interface AgentWarRoomProps {
  trace: AgentTraceEvent[];
  isLoading: boolean;
}

const AGENT_META = {
  mastermind: {
    name: "Mastermind",
    role: "Breaks task into steps",
    icon: Brain,
    accent: "border-sky-500/40 bg-sky-500/10 text-sky-300",
  },
  workhorse: {
    name: "Workhorse",
    role: "Drafts & revises plan",
    icon: Hammer,
    accent: "border-amber-500/40 bg-amber-500/10 text-amber-300",
  },
  devils_advocate: {
    name: "Devil's Advocate",
    role: "Audits risks & math",
    icon: ShieldAlert,
    accent: "border-rose-500/40 bg-rose-500/10 text-rose-300",
  },
  system: {
    name: "System",
    role: "Validator",
    icon: CheckCircle2,
    accent: "border-slate-700 bg-slate-800 text-slate-300",
  },
} as const;

export function AgentWarRoom({ trace, isLoading }: AgentWarRoomProps) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-white">Agent Trio War Room</h2>
          <p className="text-xs text-slate-400">
            Live collaboration trace &amp; deterministic risk checks
          </p>
        </div>
        {isLoading && (
          <span className="animate-pulse rounded-full bg-amber-500/20 px-3 py-1 text-xs font-medium text-amber-300">
            Streaming...
          </span>
        )}
      </div>

      {trace.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 p-6 text-center text-sm text-slate-400">
          Submit an Event Brief to watch Mastermind, Workhorse, and Devil&apos;s
          Advocate plan, critique, and verify your event in real time.
        </div>
      ) : (
        <div className="space-y-3">
          {trace.map((event, idx) => {
            const meta = AGENT_META[event.agent];
            const Icon = meta.icon;
            return (
              <div
                key={`${event.agent}-${event.round_number}-${idx}`}
                className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold ${meta.accent}`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      {meta.name}
                    </span>
                    <span className="text-xs text-slate-400">
                      {event.agent === "mastermind"
                        ? "Planning"
                        : `Round ${event.round_number}`}
                    </span>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      event.status === "approved"
                        ? "bg-emerald-500/20 text-emerald-300"
                        : event.status === "changes_requested"
                          ? "bg-rose-500/20 text-rose-300"
                          : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {event.status.replace("_", " ")}
                  </span>
                </div>

                <p className="mt-2 text-sm text-slate-200">{event.summary}</p>

                {event.issues.length > 0 && (
                  <ul className="mt-2.5 space-y-1.5">
                    {event.issues.map((issue, issueIdx) => (
                      <li
                        key={issueIdx}
                        className="flex items-start gap-2 rounded-lg border border-rose-500/30 bg-rose-950/30 px-3 py-2 text-xs text-rose-200"
                      >
                        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
                        <div>
                          <span className="font-semibold uppercase">
                            [{issue.category}]
                          </span>{" "}
                          {issue.description}{" "}
                          <span className="text-rose-300">
                            → Fix: {issue.fix_instruction}
                          </span>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
