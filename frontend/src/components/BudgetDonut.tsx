import { CheckCircle2 } from "lucide-react";
import type { BudgetItem } from "../types/planner";
import { formatMoney } from "../utils/currency";

interface BudgetDonutProps {
  items: BudgetItem[];
  totalBudget: number;
  currency: string;
  isBudgetVerified: boolean;
}

const SLICE_PALETTE = [
  { stroke: "#c4b5fd", dot: "bg-violet-300" },
  { stroke: "#fed7aa", dot: "bg-orange-200" },
  { stroke: "#fbcfe8", dot: "bg-pink-200" },
  { stroke: "#cbd5e1", dot: "bg-slate-300" },
  { stroke: "#bbf7d0", dot: "bg-emerald-200" },
  { stroke: "#bae6fd", dot: "bg-sky-200" },
] as const;

export function BudgetDonut({
  items,
  totalBudget,
  currency,
  isBudgetVerified,
}: BudgetDonutProps) {
  const totalAllocated = items.reduce(
    (sum, item) => sum + item.allocated_amount,
    0,
  );
  const divisor = totalAllocated > 0 ? totalAllocated : 1;
  const radius = 38;
  const circumference = 2 * Math.PI * radius;

  const segments = items.reduce<
    Array<{ item: BudgetItem; len: number; offset: number; colorIndex: number }>
  >((acc, item, index) => {
    const prevOffset =
      acc.length > 0 ? acc[acc.length - 1].offset + acc[acc.length - 1].len : 0;
    const len = (item.allocated_amount / divisor) * circumference;
    acc.push({
      item,
      len,
      offset: prevOffset,
      colorIndex: index % SLICE_PALETTE.length,
    });
    return acc;
  }, []);

  return (
    <div className="trio-card rounded-2xl p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-zinc-900">Budget split</h2>
          <p className="text-xs text-zinc-500">
            Allocation across event expenses
          </p>
        </div>
        <span className="text-lg font-semibold tracking-tight text-zinc-900">
          {formatMoney(totalBudget, currency)}
        </span>
      </div>

      <div className="mt-4 flex flex-col items-center gap-4 sm:flex-row">
        <div className="relative flex h-28 w-28 shrink-0 items-center justify-center">
          <svg
            viewBox="0 0 100 100"
            role="img"
            aria-label={`Budget split donut chart totaling ${formatMoney(totalAllocated, currency)}`}
            className="h-28 w-28 -rotate-90"
          >
            <circle
              cx="50"
              cy="50"
              r={radius}
              fill="none"
              stroke="#f4f4f5"
              strokeWidth="15"
            />
            {segments.map(({ item, len, offset, colorIndex }) => (
              <circle
                key={item.category}
                cx="50"
                cy="50"
                r={radius}
                fill="none"
                stroke={SLICE_PALETTE[colorIndex].stroke}
                strokeWidth="15"
                strokeDasharray={`${len} ${circumference}`}
                strokeDashoffset={-offset}
              />
            ))}
          </svg>
          <span className="absolute text-xs font-semibold text-zinc-900">
            {formatMoney(totalAllocated, currency)}
          </span>
        </div>

        <ul className="w-full space-y-1.5 text-xs">
          {segments.map(({ item, colorIndex }) => (
            <li
              key={item.category}
              className="flex items-center justify-between gap-2"
            >
              <span className="inline-flex items-center gap-2 truncate text-zinc-600">
                <span
                  className={`h-2 w-2 shrink-0 rounded-full ${SLICE_PALETTE[colorIndex].dot}`}
                />
                <span className="truncate">{item.category}</span>
              </span>
              <span className="shrink-0 font-medium text-zinc-800">
                {formatMoney(item.allocated_amount, currency)}
              </span>
            </li>
          ))}
        </ul>
      </div>

      {isBudgetVerified ? (
        <div className="mt-4 flex items-center justify-center gap-1.5 rounded-full bg-emerald-50 py-1.5 text-xs font-medium text-emerald-800 ring-1 ring-emerald-200/70">
          <CheckCircle2 aria-hidden="true" className="h-3.5 w-3.5" />
          Budget verified
        </div>
      ) : (
        <div className="mt-4 flex items-center justify-center rounded-full bg-amber-50 py-1.5 text-xs font-medium text-amber-900 ring-1 ring-amber-200/70">
          Allocated {formatMoney(totalAllocated, currency)} of{" "}
          {formatMoney(totalBudget, currency)}
        </div>
      )}
    </div>
  );
}
