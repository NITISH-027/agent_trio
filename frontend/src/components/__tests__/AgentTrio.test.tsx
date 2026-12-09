import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AgentWarRoom } from "../AgentWarRoom";
import { EventForm } from "../EventForm";
import { PlanResults } from "../PlanResults";
import type { AgentTraceEvent, EventPlanResponse } from "../../types/planner";

afterEach(cleanup);

function samplePlan(budgetTotal = 50000): EventPlanResponse {
  return {
    brief: {
      event_type: "College Fest",
      event_date: "2026-12-20",
      total_budget: budgetTotal,
      guest_count: 250,
      currency: "INR",
      notes: "Tech fest",
    },
    assignment: {
      strategy_summary: "Plan within hard budget.",
      steps: [
        { step_id: "S1", objective: "Schedule", constraints: "No overlaps" },
        { step_id: "S2", objective: "Budget", constraints: "Exact sum" },
      ],
    },
    artifact: {
      schedule: [
        {
          start_time: "09:00",
          end_time: "10:00",
          title: "Registration",
          owner: "Registration Lead",
          notes: "",
        },
      ],
      budget: [
        { category: "Venue", allocated_amount: 30000, rationale: "Main hall" },
        { category: "Catering", allocated_amount: 20000, rationale: "Lunch" },
      ],
      checklist: [
        {
          task: "Confirm power backup",
          due_timing: "1 week before",
          priority: "high",
          is_done: false,
        },
      ],
    },
    final_critique: { is_approved: true, summary: "Approved.", issues: [] },
    revision_rounds: 1,
    trace: [],
  };
}

describe("EventForm", () => {
  it("renders demo banner when key missing and submits brief", () => {
    const onSubmit = vi.fn();
    render(
      <EventForm
        isLoading={false}
        error={null}
        isDemoMode
        onSubmit={onSubmit}
        onRetry={vi.fn()}
      />,
    );
    expect(screen.getByText(/Demo mode: GEMINI_API_KEY is not set/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Workshop" }));
    fireEvent.click(screen.getByRole("button", { name: /Launch the trio/i }));
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ event_type: "Workshop", guest_count: 250 }),
    );
  });
});

describe("AgentWarRoom", () => {
  it("shows Planning for Mastermind and renders risk badges", () => {
    const trace: AgentTraceEvent[] = [
      {
        agent: "mastermind",
        round_number: 0,
        status: "completed",
        summary: "Decomposed into steps",
        issues: [],
      },
      {
        agent: "devils_advocate",
        round_number: 1,
        status: "changes_requested",
        summary: "Found risk",
        issues: [
          {
            severity: "blocker",
            category: "budget_mismatch",
            description: "Off by 100",
            fix_instruction: "Reallocate",
          },
        ],
      },
    ];
    render(
      <AgentWarRoom
        trace={trace}
        plan={null}
        isLoading={false}
        error={null}
        onHome={vi.fn()}
        onRetry={vi.fn()}
      />,
    );
    expect(screen.getByText(/Planning · STRATEGIST/i)).toBeInTheDocument();
    expect(screen.getByText(/budget mismatch/i)).toBeInTheDocument();
  });
});

describe("PlanResults", () => {
  it("shows Budget verified when totals match and lets user tick checklist", () => {
    render(
      <PlanResults
        plan={samplePlan(50000)}
        prompts={{ mastermind: "Prompt text" }}
        onHome={vi.fn()}
        onViewTrace={vi.fn()}
      />,
    );
    expect(screen.getByText("Budget verified")).toBeInTheDocument();
    expect(screen.getByText("0 of 1 completed")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Confirm power backup"));
    expect(screen.getByText("1 of 1 completed")).toBeInTheDocument();
  });

  it("hides Budget verified when budget does not sum to total_budget", () => {
    render(
      <PlanResults
        plan={samplePlan(60000)}
        prompts={{}}
        onHome={vi.fn()}
        onViewTrace={vi.fn()}
      />,
    );
    expect(screen.queryByText("Budget verified")).not.toBeInTheDocument();
  });
});
