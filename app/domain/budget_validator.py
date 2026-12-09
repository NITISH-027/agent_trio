"""Deterministic budget validation helpers."""

from app.domain.models import BudgetItem, CritiqueIssue, EventBrief

MAX_BUDGET_TOLERANCE = 0.01
MAX_TOTAL_BUDGET = 100_000_000.0


def is_budget_verified(brief: EventBrief, budget: tuple[BudgetItem, ...]) -> bool:
    """Return True when budget items are non-negative and sum to total_budget."""
    if not budget or any(item.allocated_amount < 0 for item in budget):
        return False
    total_spent = sum(item.allocated_amount for item in budget)
    return abs(total_spent - brief.total_budget) <= MAX_BUDGET_TOLERANCE


def validate_budget(
    brief: EventBrief, budget: tuple[BudgetItem, ...]
) -> list[CritiqueIssue]:
    """Check budget allocations for missing, negative, or mismatched totals."""
    if not budget:
        return [
            CritiqueIssue(
                severity="blocker",
                category="budget_missing",
                description="Budget split is empty.",
                fix_instruction="Provide an itemized budget split.",
            )
        ]
    issues = [
        issue for item in budget if (issue := _validate_budget_item(item)) is not None
    ]
    if (total_issue := _validate_budget_total(brief, budget)) is not None:
        issues.append(total_issue)
    return issues


def _validate_budget_item(item: BudgetItem) -> CritiqueIssue | None:
    """Validate that a single budget category is non-negative."""
    if item.allocated_amount >= 0:
        return None
    return CritiqueIssue(
        severity="blocker",
        category="negative_budget",
        description=(
            f"Category '{item.category}' has negative amount {item.allocated_amount}."
        ),
        fix_instruction=f"Set '{item.category}' amount >= 0.",
    )


def _validate_budget_total(
    brief: EventBrief, budget: tuple[BudgetItem, ...]
) -> CritiqueIssue | None:
    """Verify total budget matches brief.total_budget within tolerance."""
    if is_budget_verified(brief, budget):
        return None
    total_spent = sum(item.allocated_amount for item in budget)
    if total_spent > brief.total_budget + MAX_BUDGET_TOLERANCE:
        return _budget_overrun_issue(brief, total_spent)
    if abs(total_spent - brief.total_budget) <= MAX_BUDGET_TOLERANCE:
        return None
    return _budget_mismatch_issue(brief, total_spent)


def _budget_overrun_issue(brief: EventBrief, total_spent: float) -> CritiqueIssue:
    """Build blocker issue when allocated budget exceeds brief.total_budget."""
    overrun = round(total_spent - brief.total_budget, 2)
    return CritiqueIssue(
        severity="blocker",
        category="budget_overrun",
        description=(
            f"Allocated total {total_spent:.2f} {brief.currency} exceeds "
            f"budget {brief.total_budget:.2f} by {overrun:.2f}."
        ),
        fix_instruction=(
            f"Reduce allocations by at least {overrun:.2f} {brief.currency} "
            "so total equals total_budget."
        ),
    )


def _budget_mismatch_issue(brief: EventBrief, total_spent: float) -> CritiqueIssue:
    """Build blocker issue when allocated budget does not match total_budget."""
    diff = round(brief.total_budget - total_spent, 2)
    return CritiqueIssue(
        severity="blocker",
        category="budget_mismatch",
        description=(
            f"Allocated total {total_spent:.2f} {brief.currency} differs "
            f"from budget {brief.total_budget:.2f} by {diff:.2f}."
        ),
        fix_instruction=(
            f"Reallocate categories so the budget split sums exactly to "
            f"{brief.total_budget:.2f} {brief.currency}."
        ),
    )
