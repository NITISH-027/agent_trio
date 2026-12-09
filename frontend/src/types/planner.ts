export interface EventBriefInput {
  event_type: string;
  event_date: string;
  total_budget: number;
  guest_count: number;
  currency: string;
  notes: string;
}

export interface AssignedStep {
  step_id: string;
  objective: string;
  constraints: string;
}

export interface ScheduleItem {
  start_time: string;
  end_time: string;
  title: string;
  owner: string;
  notes: string;
}

export interface BudgetItem {
  category: string;
  allocated_amount: number;
  rationale: string;
}

export interface ChecklistItem {
  task: string;
  due_timing: string;
  priority: "high" | "medium" | "low";
  is_done: boolean;
}

export interface CritiqueIssue {
  severity: "blocker" | "warning";
  category: string;
  description: string;
  fix_instruction: string;
}

export interface AgentTraceEvent {
  agent: "mastermind" | "workhorse" | "devils_advocate" | "system";
  round_number: number;
  status: string;
  summary: string;
  issues: CritiqueIssue[];
}

export interface EventPlanResponse {
  brief: EventBriefInput;
  assignment: {
    strategy_summary: string;
    steps: AssignedStep[];
  };
  artifact: {
    schedule: ScheduleItem[];
    budget: BudgetItem[];
    checklist: ChecklistItem[];
  };
  final_critique: {
    is_approved: boolean;
    summary: string;
    issues: CritiqueIssue[];
  };
  revision_rounds: number;
  trace: AgentTraceEvent[];
}
