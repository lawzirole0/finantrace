from decimal import Decimal
from typing import Dict, List

IMPROVEMENT_TIPS = [
    {
        "icon": "receipt_long",
        "title": "Log every transaction the same day",
        "description": "Small unrecorded transactions add up fast. Record income and expenses immediately — even ₦500 transport costs. Use the Daily Hub to track daily entries.",
    },
    {
        "icon": "account_balance",
        "title": "Keep business separate from personal",
        "description": "Mixing funds is the #1 cause of book errors. Open a dedicated business account so every transaction is clearly yours or the business's.",
    },
    {
        "icon": "trending_down",
        "title": "Review expenses weekly, not monthly",
        "description": "Weekly reviews catch leaks early. Set a reminder every Friday to scan your withdrawals for anything unusual or unnecessary.",
    },
    {
        "icon": "savings",
        "title": "Build a cash reserve for discrepancies",
        "description": "Set aside 5-10% of monthly revenue as a buffer. When discrepancies happen (and they will), you won't be forced to guess the numbers.",
    },
    {
        "icon": "fact_check",
        "title": "Use the same source for all numbers",
        "description": "Don't mix bank statement figures with manual logs. Pick one source (your bank app) as the single source of truth for all entries.",
    },
    {
        "icon": "notifications_active",
        "title": "Set up balance alerts",
        "description": "Most Nigerian banks let you set SMS/email alerts for all transactions. Enable them so you never miss a debit or credit notification.",
    },
    {
        "icon": "sync",
        "title": "Reconcile at least twice a week",
        "description": "Monthly reconciliation is too late. Running this check twice a week means errors take 2 days to catch instead of 30.",
    },
    {
        "icon": "assignment",
        "title": "Track inventory if you sell products",
        "description": "Inventory shrinkage (theft, damage, expiry) looks like a financial discrepancy. Use the Daily Hub notes to log stock movements separately.",
    },
]


class TraceResult:
    def __init__(self, opening: Decimal, deposits: Decimal, withdrawals: Decimal, closing: Decimal):
        self.opening = opening
        self.deposits = deposits
        self.withdrawals = withdrawals
        self.closing = closing
        self.expected_closing = opening + deposits - withdrawals
        self.difference = closing - self.expected_closing
        self.is_balanced = (self.difference == 0)

    def loss_percent(self) -> float:
        total_flow = abs(self.deposits) + abs(self.withdrawals)
        if total_flow == 0:
            return 0.0
        return float(abs(self.difference) / total_flow * 100)

    def get_suggestions(self) -> List[Dict[str, str]]:
        if self.is_balanced:
            return []
        suggestions = []
        diff = abs(self.difference)

        if self.difference < 0:
            suggestions.append({
                "icon": "payments",
                "title": "Missing deposit",
                "description": f"A {diff} deposit may not have been recorded. Check if a transaction was missed."
            })
            suggestions.append({
                "icon": "repeat",
                "title": "Duplicate withdrawal",
                "description": f"A {diff} withdrawal might be logged twice. Review your recent withdrawals."
            })
        else:
            suggestions.append({
                "icon": "payments",
                "title": "Missing withdrawal",
                "description": f"A {diff} withdrawal may not have been recorded. Check for unlogged expenses."
            })
            suggestions.append({
                "icon": "repeat",
                "title": "Duplicate deposit",
                "description": f"A {diff} deposit might be logged twice. Review your recent deposits."
            })

        suggestions.append({
            "icon": "edit_note",
            "title": "Data entry error",
            "description": "One of the numbers may have been typed incorrectly. Double-check each entry."
        })
        return suggestions

    def get_improvement_tips(self) -> List[Dict[str, str]]:
        loss_pct = self.loss_percent()
        if loss_pct > 20:
            return IMPROVEMENT_TIPS[:4]
        elif loss_pct > 5:
            return IMPROVEMENT_TIPS[:2]
        return []

    def to_context(self) -> Dict:
        return {
            "balanced": self.is_balanced,
            "opening": self.opening,
            "deposits": self.deposits,
            "withdrawals": self.withdrawals,
            "closing": self.closing,
            "expected_closing": self.expected_closing,
            "difference": self.difference,
            "loss_percent": self.loss_percent(),
            "suggestions": self.get_suggestions(),
            "improvement_tips": self.get_improvement_tips(),
        }
