import { CheckCircle2 } from "lucide-react";
import type { BudgetItem } from "../types/planner";
import { formatMoney } from "../utils/currency";

interface BudgetDetailsCardProps {
  items: BudgetItem[];
  totalAllocated: number;
  totalBudget: number;
  currency: string;
  isBudgetVerified: boolean;
}

export function BudgetDetailsCard({
  items,
  totalAllocated,
  totalBudget,
  currency,
  isBudgetVerified,
}: BudgetDetailsCardProps) {
  return (
    <div className="trio-card rounded-2xl p-5 sm:p-6">
      <div className="mb-4 flex items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-zinc-900">
            Detailed budget breakdown
          </h2>
          <p className="text-xs text-zinc-500">
            {formatMoney(totalAllocated, currency)} of{" "}
            {formatMoney(totalBudget, currency)} allocated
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
        {items.map((item) => {
          const pct = Math.round((item.allocated_amount / totalBudget) * 100);
          return (
            <div key={item.category} className="py-3.5">
              <div className="flex items-center justify-between gap-2 text-sm">
                <span className="font-semibold text-zinc-900">
                  {item.category}
                </span>
                <span className="font-mono font-medium text-zinc-800">
                  {formatMoney(item.allocated_amount, currency)} ({pct}%)
                </span>
              </div>
              <p className="mt-1 text-xs text-zinc-500">{item.rationale}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
