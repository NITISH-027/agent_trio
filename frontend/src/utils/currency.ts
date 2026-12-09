import type { BudgetItem } from "../types/planner";

const CURRENCY_SYMBOLS: Record<string, string> = {
  INR: "₹",
  USD: "$",
  EUR: "€",
};

export function currencySymbol(currency: string): string {
  return CURRENCY_SYMBOLS[currency.toUpperCase()] ?? `${currency} `;
}

export function formatMoney(amount: number, currency: string): string {
  return `${currencySymbol(currency)}${amount.toLocaleString()}`;
}

export function sumBudgetAllocated(items: BudgetItem[]): number {
  return items.reduce((sum, item) => sum + item.allocated_amount, 0);
}
