import { useState } from "react";
import {
  CheckCircle2,
  CheckSquare,
  Clock,
  Copy,
  Download,
  FileCode2,
  Wallet,
} from "lucide-react";
import type { EventPlanResponse } from "../types/planner";
import { formatPlanAsMarkdown } from "../utils/exportMarkdown";

interface PlanResultsProps {
  plan: EventPlanResponse | null;
  prompts: Record<string, string>;
}

type TabKey = "schedule" | "budget" | "checklist" | "prompts";

export function PlanResults({ plan, prompts }: PlanResultsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("schedule");
  const [checkedTasks, setCheckedTasks] = useState<Record<number, boolean>>({});
  const [copied, setCopied] = useState(false);

  const handleCopyMarkdown = async () => {
    if (!plan) return;
    await navigator.clipboard.writeText(formatPlanAsMarkdown(plan));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadJson = () => {
    if (!plan) return;
    const blob = new Blob([JSON.stringify(plan, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${plan.brief.event_type.toLowerCase().replace(/\s+/g, "-")}-plan.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const toggleTask = (idx: number) => {
    setCheckedTasks((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const totalAllocated = plan
    ? plan.artifact.budget.reduce((sum, item) => sum + item.allocated_amount, 0)
    : 0;
  const isBudgetVerified = Boolean(
    plan &&
      plan.artifact.budget.length > 0 &&
      Math.abs(totalAllocated - plan.brief.total_budget) <= 0.01,
  );

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {(
            [
              { key: "schedule", label: "Schedule", icon: Clock },
              { key: "budget", label: "Budget Split", icon: Wallet },
              { key: "checklist", label: "Checklist", icon: CheckSquare },
              { key: "prompts", label: "Agent Prompts", icon: FileCode2 },
            ] as const
          ).map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              type="button"
              onClick={() => setActiveTab(key)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                activeTab === key
                  ? "bg-amber-500 text-slate-950"
                  : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {label}
            </button>
          ))}
        </div>

        {plan && (
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleCopyMarkdown}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:border-amber-400"
            >
              <Copy className="h-3.5 w-3.5" />
              {copied ? "Copied!" : "Copy MD"}
            </button>
            <button
              type="button"
              onClick={handleDownloadJson}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:border-amber-400"
            >
              <Download className="h-3.5 w-3.5" />
              JSON
            </button>
          </div>
        )}
      </div>

      {activeTab === "prompts" ? (
        <div className="space-y-3">
          {Object.entries(prompts).map(([role, text]) => (
            <div
              key={role}
              className="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5"
            >
              <div className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-amber-400">
                {role.replace("_", " ")}
              </div>
              <pre className="whitespace-pre-wrap font-mono text-xs text-slate-300">
                {text}
              </pre>
            </div>
          ))}
        </div>
      ) : !plan ? (
        <div className="rounded-xl border border-dashed border-slate-800 p-8 text-center text-sm text-slate-400">
          Your verified Schedule, Budget Split, and Checklist will appear here.
        </div>
      ) : activeTab === "schedule" ? (
        <div className="space-y-2.5">
          {plan.artifact.schedule.map((slot, idx) => (
            <div
              key={idx}
              className="flex flex-col justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 sm:flex-row sm:items-center"
            >
              <div>
                <div className="text-sm font-semibold text-white">{slot.title}</div>
                {slot.notes && (
                  <p className="text-xs text-slate-400">{slot.notes}</p>
                )}
              </div>
              <div className="flex items-center gap-3 text-xs">
                <span className="rounded-md bg-slate-800 px-2 py-1 text-slate-300">
                  {slot.owner}
                </span>
                <span className="font-mono font-semibold text-amber-300">
                  {slot.start_time} – {slot.end_time}
                </span>
              </div>
            </div>
          ))}
        </div>
      ) : activeTab === "budget" ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 px-4 py-3 text-sm">
            <div className="flex items-center gap-2">
              <span className="text-slate-300">Total Allocated</span>
              {isBudgetVerified && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Budget verified
                </span>
              )}
            </div>
            <span className="font-mono font-bold text-emerald-300">
              {totalAllocated.toLocaleString()} /{" "}
              {plan.brief.total_budget.toLocaleString()} {plan.brief.currency}
            </span>
          </div>
          {plan.artifact.budget.map((item, idx) => {
            const pct = Math.min(
              100,
              Math.round((item.allocated_amount / plan.brief.total_budget) * 100),
            );
            return (
              <div
                key={idx}
                className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5"
              >
                <div className="flex items-center justify-between text-sm">
                  <span className="font-semibold text-white">{item.category}</span>
                  <span className="font-mono text-amber-300">
                    {item.allocated_amount.toLocaleString()} {plan.brief.currency} (
                    {pct}%)
                  </span>
                </div>
                <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-amber-400 to-rose-400"
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <p className="mt-1.5 text-xs text-slate-400">{item.rationale}</p>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="space-y-2">
          {plan.artifact.checklist.map((item, idx) => {
            const isDone = checkedTasks[idx] ?? item.is_done;
            return (
              <label
                key={idx}
                className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 hover:border-slate-700"
              >
                <div className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    checked={isDone}
                    onChange={() => toggleTask(idx)}
                    className="h-4 w-4 rounded accent-amber-500"
                  />
                  <span
                    className={`text-sm ${
                      isDone ? "text-slate-500 line-through" : "text-slate-100"
                    }`}
                  >
                    {item.task}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-slate-400">{item.due_timing}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 font-semibold uppercase ${
                      item.priority === "high"
                        ? "bg-rose-500/20 text-rose-300"
                        : item.priority === "medium"
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {item.priority}
                  </span>
                </div>
              </label>
            );
          })}
        </div>
      )}
    </div>
  );
}
