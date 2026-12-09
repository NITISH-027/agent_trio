import type { EventPlanResponse } from "../types/planner";
import { sumBudgetAllocated } from "./currency";

export function formatPlanAsMarkdown(plan: EventPlanResponse): string {
  const { brief, artifact, final_critique } = plan;
  const totalAllocated = sumBudgetAllocated(artifact.budget);

  const scheduleLines = artifact.schedule.map(
    (item) =>
      `- **${item.start_time} - ${item.end_time}**: ${item.title} *(Owner: ${item.owner})*${item.notes ? ` — ${item.notes}` : ""}`,
  );

  const budgetLines = artifact.budget.map(
    (item) =>
      `| ${item.category} | ${item.allocated_amount.toLocaleString()} ${brief.currency} | ${item.rationale} |`,
  );

  const checklistLines = artifact.checklist.map(
    (item) =>
      `- [${item.is_done ? "x" : " "}] **[${item.priority.toUpperCase()}]** ${item.task} *(Due: ${item.due_timing})*`,
  );

  return [
    `# ${brief.event_type} — Event Plan`,
    `- **Date:** ${brief.event_date}`,
    `- **Guests:** ${brief.guest_count}`,
    `- **Budget:** ${totalAllocated.toLocaleString()} / ${brief.total_budget.toLocaleString()} ${brief.currency}`,
    `- **Devil's Advocate Verdict:** ${final_critique.is_approved ? "Approved" : "Needs Review"} (${final_critique.summary})`,
    "",
    "## Schedule",
    ...scheduleLines,
    "",
    "## Budget Split",
    "| Category | Allocated | Rationale |",
    "| :--- | ---: | :--- |",
    ...budgetLines,
    "",
    "## Preparation Checklist",
    ...checklistLines,
  ].join("\n");
}
