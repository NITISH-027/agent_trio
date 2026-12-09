import { useState } from "react";
import {
  Activity,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileCode2,
  Plus,
} from "lucide-react";
import type { EventPlanResponse } from "../types/planner";
import { formatMoney, sumBudgetAllocated } from "../utils/currency";
import { formatPlanAsMarkdown } from "../utils/exportMarkdown";
import { WorkspaceHeader } from "./BrandMark";
import { BudgetDonut } from "./BudgetDonut";
import { ChecklistCard } from "./ChecklistCard";
import { PromptsDrawer } from "./PromptsDrawer";
import { ScheduleTimelineCard } from "./ScheduleTimelineCard";

interface PlanResultsProps {
  plan: EventPlanResponse;
  prompts: Record<string, string>;
  onHome: () => void;
  onViewTrace: () => void;
}

type TabKey = "schedule" | "budget" | "checklist";

const COPY_FEEDBACK_MS = 2000;
const BUDGET_TOLERANCE = 0.01;

export function PlanResults({
  plan,
  prompts,
  onHome,
  onViewTrace,
}: PlanResultsProps) {
  const [activeTab, setActiveTab] = useState<TabKey>("schedule");
  const [checkedTasks, setCheckedTasks] = useState<Record<number, boolean>>({});
  const [copyStatus, setCopyStatus] = useState<"idle" | "copied" | "failed">("idle");
  const [showPrompts, setShowPrompts] = useState(false);

  const totalAllocated = sumBudgetAllocated(plan.artifact.budget);
  const isBudgetVerified =
    plan.artifact.budget.length > 0 &&
    Math.abs(totalAllocated - plan.brief.total_budget) <= BUDGET_TOLERANCE;

  const toggleTask = (idx: number) => {
    setCheckedTasks((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const handleCopyMarkdown = async () => {
    try {
      await navigator.clipboard.writeText(formatPlanAsMarkdown(plan));
      setCopyStatus("copied");
    } catch {
      setCopyStatus("failed");
    }
    setTimeout(() => setCopyStatus("idle"), COPY_FEEDBACK_MS);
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

  const copyLabel =
    copyStatus === "copied"
      ? "Copied!"
      : copyStatus === "failed"
        ? "Clipboard blocked"
        : "Copy as Markdown";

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
          <PromptsDrawer
            prompts={prompts}
            onClose={() => setShowPrompts(false)}
          />
        )}

        {activeTab === "schedule" && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <ScheduleTimelineCard schedule={plan.artifact.schedule} />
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
              {copyLabel}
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
