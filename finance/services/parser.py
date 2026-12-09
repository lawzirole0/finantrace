from decimal import Decimal, InvalidOperation
import re


INCOME_KEYWORDS = {
    'got', 'received', 'receive', 'client', 'clients', 'sale', 'sales',
    'payment', 'paid me', 'deposit', 'transfer', 'earned', 'earn',
    'profit', 'revenue', 'income', 'salary', 'wage', 'upi', 'pos',
    'bank transfer', 'customer', 'job', 'contract', 'gig', 'work',
    'paystack', 'flutterwave', 'moniepoint', 'opay', 'paga',
    'credit', 'refund', 'cashout',
}

EXPENSE_KEYWORDS = {
    'spent', 'spend', 'spending', 'paid', 'pay', 'bought', 'buy',
    'transport', 'okada', 'keke', 'danfo', 'bus', 'fuel', 'petrol',
    'diesel', 'food', 'rice', 'beans', 'chop', 'eat', 'restaurant',
    'mama put', 'provision', 'market', 'airtime', 'data', 'recharge',
    'mtn', 'glo', 'airtel', '9mobile', 'electricity', 'light bill',
    'nepa', 'water', 'rent', 'shop', 'supplies', 'stock',
    'raw material', 'delivery', 'logistics', 'shipping',
    'advert', 'ads', 'marketing', 'printing', 'stationery',
    'repair', 'maintenance', 'medicine', 'drug', 'health',
    'school fees', 'school', 'tithe', 'offering', 'church',
    'gift', 'birthday', 'wedding', 'party',
    'subscription', 'netflix', 'spotify', 'software',
    'bags', 'materials', 'goods', 'inventory',
}

CATEGORY_MAP = {
    'electric|inverter|solar|generator|gen|fuel|diesel|petrol|gas': 'Power & Fuel',
    'internet|wifi|router|broadband': 'Internet',
    'pos|withdrawal|withdraw|cash|bank charge|stamp duty|card': 'Banking',
    'paystack|flutterwave|moniepoint|opay|paga|palmpay': 'Payment Platform',
    'transport|okada|keke|danfo|bus|fare': 'Transport',
    'food|rice|beans|chop|eat|restaurant|mama put|provision|market|drink|meat|fish|egg|garri': 'Food & Drinks',
    'airtime|data|recharge|mtn|glo|airtel|9mobile|phone': 'Phone & Data',
    'electricity|light bill|nepa|water|rent': 'Bills & Utilities',
    'shop|supplies|stock|raw material|delivery|logistics|shipping|bags|materials|goods|inventory': 'Business Supplies',
    'advert|ads|marketing|printing|stationery': 'Marketing',
    'medicine|drug|health|hospital|clinic|pharmacy': 'Health',
    'school fees|school|tutor|lesson|books': 'Education',
    'repair|maintenance|mechanic|fix': 'Maintenance',
    'subscription|netflix|spotify|software|hosting|domain': 'Subscriptions',
    'salary|wage|staff|worker|employee|helper': 'Staff',
    'gift|birthday|wedding|party|offering|tithe|church': 'Personal',
}


def parse_transaction(text: str) -> dict:
    text = text.strip().lower()
    if not text:
        return {}

    words = set(text.split())
    is_expense = bool(words & EXPENSE_KEYWORDS)
    is_income = bool(words & INCOME_KEYWORDS)

    if is_expense and not is_income:
        ttype = 'expense'
    elif is_income and not is_expense:
        ttype = 'income'
    else:
        if any(w in text for w in ['spent', 'spend', 'paid', 'bought', 'buy', 'transport', 'food']):
            ttype = 'expense'
        elif any(w in text for w in ['got', 'received', 'client', 'payment', 'sale', 'salary', 'earned']):
            ttype = 'income'
        else:
            ttype = 'expense'

    amounts = re.findall(r'(?:₦|N|naira)?\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)\s*(?:k|kobo)?', text.replace('₦', 'N'))
    amount = Decimal('0')
    for a in amounts:
        parsed = Decimal(a.replace(',', ''))
        if parsed > amount:
            amount = parsed
    if amount == 0:
        amount = Decimal('0')

    vendor = text
    for prefix in ['i spent', 'i paid', 'i bought', 'spent', 'paid', 'bought',
                   'i got', 'i received', 'received', 'got', 'earned', 'i earned',
                   'i made', 'made', 'pay', 'spend', 'spending']:
        if vendor.startswith(prefix):
            vendor = vendor[len(prefix):].strip()

    vendor = re.sub(r'₦[\d,.]+', '', vendor)
    vendor = re.sub(r'[\d,.]+', '', vendor, count=1)
    vendor = re.sub(r'^(on |for |from )', '', vendor.strip())
    vendor = vendor.strip(' ,.-').strip()
    if not vendor:
        vendor = text.split()[-1] if text.split() else 'Unknown'

    vendor = vendor[:200]

    category = 'General'
    for pattern, cat in CATEGORY_MAP.items():
        if re.search(pattern, text):
            category = cat
            break

    return {
        'vendor': vendor.title(),
        'amount': amount,
        'transaction_type': ttype,
        'notes': category,
    }
