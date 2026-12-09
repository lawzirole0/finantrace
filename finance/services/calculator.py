from decimal import Decimal
from django.db.models import Sum, Count, Q
from ..models import Transaction


def get_cash_flow_summary(user) -> dict:
    agg = Transaction.objects.filter(user=user).aggregate(
        total_income=Sum('amount', filter=Q(transaction_type='income')),
        total_expenses=Sum('amount', filter=Q(transaction_type='expense')),
        matched_count=Count('id', filter=Q(status='matched')),
        discrepancy_count=Count('id', filter=Q(status='discrepancy')),
        total=Count('id'),
    )
    total_income = agg['total_income'] or Decimal('0')
    total_expenses = agg['total_expenses'] or Decimal('0')
    total = agg['total'] or 0
    matched = agg['matched_count'] or 0
    accuracy = (matched / total * 100) if total > 0 else 100

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_profit": total_income - total_expenses,
        "matched_count": matched,
        "discrepancy_count": agg['discrepancy_count'] or 0,
        "accuracy": round(accuracy, 1),
    }
