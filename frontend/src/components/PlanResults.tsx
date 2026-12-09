import { useState } from "react";
import {
  Activity,
  Calendar,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileCode2,
  Plus,
} from "lucide-react";
import type { EventPlanResponse } from "../types/planner";
import { formatMoney } from "../utils/currency";
import { formatPlanAsMarkdown } from "../utils/exportMarkdown";
import { WorkspaceHeader } from "./BrandMark";
import { BudgetDonut } from "./BudgetDonut";
import { ChecklistCard } from "./ChecklistCard";

interface PlanResultsProps {
  plan: EventPlanResponse;
  prompts: Record<string, string>;
  onHome: () => void;
  onViewTrace: () => void;
}

type TabKey = "schedule" | "budget" | "checklist";

const ROLE_STYLES = [
  { dot: "bg-orange-300", pill: "bg-orange-50 text-orange-700" },
  { dot: "bg-zinc-400", pill: "bg-zinc-100 text-zinc-700" },
  { dot: "bg-violet-400", pill: "bg-violet-50 text-violet-700" },
  { dot: "bg-emerald-400", pill: "bg-emerald-50 text-emerald-700" },
] as const;

export function PlanResults({
  plan,
  prompts,
  onHome,
  onViewTrace,
}: PlanResultsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("schedule");
  const [checkedTasks, setCheckedTasks] = useState<Record<number, boolean>>({});
  const [copied, setCopied] = useState(false);
  const [showPrompts, setShowPrompts] = useState(false);

  const schedule = plan.artifact.schedule;
  const timeSpan =
    schedule.length > 0
      ? `${schedule[0].start_time} – ${schedule[schedule.length - 1].end_time}`
      : "Full day";

  const totalAllocated = plan.artifact.budget.reduce(
    (sum, item) => sum + item.allocated_amount,
    0,
  );
  const isBudgetVerified =
    plan.artifact.budget.length > 0 &&
    Math.abs(totalAllocated - plan.brief.total_budget) <= 0.01;

  const toggleTask = (idx: number) => {
    setCheckedTasks((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const handleCopyMarkdown = async () => {
    await navigator.clipboard.writeText(formatPlanAsMarkdown(plan));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadJson = () => {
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

  return (
    <div className="min-h-screen pb-14">
      <WorkspaceHeader
        onHome={onHome}
        rightSlot={
          <>
            <button
              type="button"
              onClick={onViewTrace}
              className="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-white px-3 py-1 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              <Activity className="h-3.5 w-3.5 text-zinc-500" />
              Agent Trace
            </button>
            <button
              type="button"
              onClick={() => setShowPrompts((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-white px-3 py-1 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              <FileCode2 className="h-3.5 w-3.5 text-zinc-500" />
              Prompts
            </button>
            <span className="rounded-full border border-zinc-200 bg-white px-3 py-1 text-xs font-medium text-zinc-700">
              Event Plan
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium text-emerald-700">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              Completed
            </span>
          </>
        }
      />

      <main className="mx-auto max-w-6xl px-4 pt-4 sm:px-6">
        <div className="mb-5">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight text-zinc-900">
              Your plan is ready
            </h1>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${
                plan.final_critique.is_approved
                  ? "bg-emerald-100 text-emerald-700"
                  : "bg-amber-100 text-amber-700"
              }`}
            >
              <Check className="h-3.5 w-3.5" />
              {plan.final_critique.is_approved
                ? "Checked and approved"
                : `Reviewed (${plan.revision_rounds} rounds)`}
            </span>
          </div>
          <p className="mt-1 text-sm text-zinc-500">
            Your event plan has been reviewed, refined, and approved by all
            three agents.
          </p>
        </div>

        <div className="mb-5 inline-flex rounded-xl bg-zinc-200/70 p-1">
          {(
            [
              { key: "schedule", label: "Schedule" },
              { key: "budget", label: "Budget" },
              { key: "checklist", label: "Checklist" },
            ] as const
          ).map(({ key, label }) => (
            <button
              key={key}
              type="button"
              onClick={() => setActiveTab(key)}
              className={`rounded-lg px-5 py-1.5 text-xs font-medium transition ${
                activeTab === key
                  ? "bg-white text-zinc-900 shadow-xs"
                  : "text-zinc-600 hover:text-zinc-900"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {showPrompts && (
          <div className="trio-card mb-5 rounded-2xl p-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-zinc-900">
                Agent Trio System Prompts
              </h2>
              <button
                type="button"
                onClick={() => setShowPrompts(false)}
                className="text-xs font-medium text-zinc-500 hover:text-zinc-900"
              >
                Close
              </button>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {Object.entries(prompts).map(([role, promptText]) => (
                <div
                  key={role}
                  className="rounded-xl border border-zinc-200 bg-zinc-50 p-3"
                >
                  <div className="mb-1 text-[11px] font-semibold tracking-wider text-zinc-500 uppercase">
                    {role.replace(/_/g, " ")}
                  </div>
                  <pre className="max-h-40 overflow-y-auto whitespace-pre-wrap font-mono text-[11px] text-zinc-700">
                    {promptText}
                  </pre>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === "schedule" && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <div className="trio-card rounded-2xl p-5 sm:p-6 lg:col-span-7">
              <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-zinc-900">
                    Event schedule
                  </h2>
                  <p className="text-xs text-zinc-500">
                    Your approved event timeline
                  </p>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-700">
                  <Calendar className="h-3.5 w-3.5 text-zinc-400" />
                  {timeSpan}
                </span>
              </div>

              <div className="relative space-y-1">
                {schedule.map((slot, idx) => {
                  const style = ROLE_STYLES[idx % ROLE_STYLES.length];
                  return (
                    <div
                      key={`${slot.start_time}-${idx}`}
                      className="grid grid-cols-[52px_18px_1fr_auto] items-center gap-3 border-b border-zinc-100 py-3 last:border-b-0"
                    >
                      <span className="font-mono text-xs font-medium text-zinc-500">
                        {slot.start_time}
                      </span>
                      <div className="relative flex justify-center">
                        {idx < schedule.length - 1 && (
                          <span className="absolute top-3 bottom-[-28px] w-px bg-zinc-200" />
                        )}
                        <span
                          className={`relative z-10 h-2 w-2 rounded-full ${style.dot}`}
                        />
                      </div>
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium text-zinc-900">
                          {slot.title}
                        </div>
                        {slot.notes && (
                          <div className="truncate text-[11px] text-zinc-400">
                            {slot.notes}
                          </div>
                        )}
                      </div>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-medium ${style.pill}`}
                      >
                        {slot.owner}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="space-y-5 lg:col-span-5">
              <BudgetDonut
                items={plan.artifact.budget}
                totalBudget={plan.brief.total_budget}
                currency={plan.brief.currency}
                isBudgetVerified={isBudgetVerified}
              />
              <ChecklistCard
                items={plan.artifact.checklist}
                checkedTasks={checkedTasks}
                onToggle={toggleTask}
              />
            </div>
          </div>
        )}

        {activeTab === "budget" && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <BudgetDonut
                items={plan.artifact.budget}
                totalBudget={plan.brief.total_budget}
                currency={plan.brief.currency}
                isBudgetVerified={isBudgetVerified}
              />
            </div>
            <div className="trio-card rounded-2xl p-5 sm:p-6 lg:col-span-7">
              <div className="mb-4 flex items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-zinc-900">
                    Detailed budget breakdown
                  </h2>
                  <p className="text-xs text-zinc-500">
                    {formatMoney(totalAllocated, plan.brief.currency)} of{" "}
                    {formatMoney(plan.brief.total_budget, plan.brief.currency)}{" "}
                    allocated
                  </p>
                </div>
                {isBudgetVerified && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-3 py-1 text-xs font-medium text-emerald-700">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Budget verified
                  </span>
                )}
              </div>
              <div className="divide-y divide-zinc-100">
                {plan.artifact.budget.map((item) => {
                  const pct = Math.round(
                    (item.allocated_amount / plan.brief.total_budget) * 100,
                  );
                  return (
                    <div key={item.category} className="py-3.5">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <span className="font-semibold text-zinc-900">
                          {item.category}
                        </span>
                        <span className="font-mono font-medium text-zinc-800">
                          {formatMoney(
                            item.allocated_amount,
                            plan.brief.currency,
                          )}{" "}
                          ({pct}%)
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-zinc-500">
                        {item.rationale}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {activeTab === "checklist" && (
          <ChecklistCard
            items={plan.artifact.checklist}
            checkedTasks={checkedTasks}
            onToggle={toggleTask}
            detailed
          />
        )}

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={handleCopyMarkdown}
              className="trio-card inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium text-zinc-800 transition hover:bg-zinc-50"
            >
              <Copy className="h-3.5 w-3.5 text-zinc-500" />
              {copied ? "Copied!" : "Copy as Markdown"}
            </button>
            <button
              type="button"
              onClick={handleDownloadJson}
              className="trio-card inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-medium text-zinc-800 transition hover:bg-zinc-50"
            >
              <Download className="h-3.5 w-3.5 text-zinc-500" />
              Download JSON
            </button>
          </div>
          <button
            type="button"
            onClick={onHome}
            className="inline-flex items-center gap-1.5 rounded-full bg-zinc-900 px-4 py-2 text-xs font-medium text-white hover:bg-zinc-800"
          >
            <Plus className="h-3.5 w-3.5" />
            New Event
          </button>
        </div>
      </main>
    </div>
  );
}
