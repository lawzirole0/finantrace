from decimal import Decimal, ROUND_HALF_UP
from math import ceil


def tr(lang: str, pidgin: str, english: str) -> str:
    return pidgin if lang == 'pidgin' else english

# ---- Constants ----
CRA_BASE = Decimal('200000')
ADDITIONAL_RELIEF = Decimal('0.20')
PENSION_RATE = Decimal('0.08')
NHF_RATE = Decimal('0.025')
NHF_MAX = Decimal('150000')
NHIS_FLAT = Decimal('15000')

PAYE_BRACKETS = [
    (Decimal('300000'), Decimal('0.07')),
    (Decimal('300000'), Decimal('0.11')),
    (Decimal('500000'), Decimal('0.15')),
    (Decimal('500000'), Decimal('0.19')),
    (Decimal('1600000'), Decimal('0.21')),
    (Decimal('0'), Decimal('0.24')),
]

VAT_RATE = Decimal('0.075')
VAT_THRESHOLD = Decimal('25000000')  # ₦25M annual turnover

CITS_RATE = Decimal('0.30')
CITS_MEDIUM_RATE = Decimal('0.20')
SMALL_CO_THRESHOLD = Decimal('25000000')
MEDIUM_CO_THRESHOLD = Decimal('100000000')

WITHHOLDING_INDIVIDUAL = Decimal('0.05')
WITHHOLDING_CORPORATE = Decimal('0.10')

CGT_RATE = Decimal('0.10')
DEV_LEVY_RATE = Decimal('0.04')
STAMP_DUTY_FLAT = Decimal('50')
STAMP_DUTY_THRESHOLD = Decimal('10000')
STAMP_DUTY_PCT = Decimal('0.0075')
BUSINESS_PREMISES_FEE = Decimal('10000')

MINIMUM_TAX_RATE = Decimal('0.01')
MINIMUM_TAX_INCOME_CAP = Decimal('360000')

# ---- Business types ----
BUSINESS_TYPES = {
    'individual_freelancer': {
        'label': 'Freelancer / Sole Proprietor',
        'description': 'You run business as an individual — no separate company registration',
        'taxes': ['PAYE (Personal Income Tax) via self-assessment', 'VAT (only if turnover > ₦25M/yr)', 'Stamp Duties on bank transfers'],
        'paye_applies': True,
        'cit_applies': False,
        'vat_applies': False,
        'vat_mandatory': False,
        'withholding_applies': False,
        'dev_levy_applies': False,
        'business_premises_applies': False,
        'stamp_duties_applies': True,
        'minimum_tax_applies': True,
    },
    'registered_business': {
        'label': 'Registered Business (BN)',
        'description': 'You have a registered business name with CAC',
        'taxes': ['PAYE on your salary from the business', 'VAT (if turnover > ₦25M/yr)', 'CIT (if profit > ₦25M/yr)', 'Withholding Tax (as agent)', 'Business Premises Reg', 'Stamp Duties'],
        'paye_applies': True,
        'cit_applies': True,
        'vat_applies': False,
        'vat_mandatory': False,
        'withholding_applies': True,
        'dev_levy_applies': True,
        'business_premises_applies': True,
        'stamp_duties_applies': True,
        'minimum_tax_applies': False,
    },
    'company_ltd': {
        'label': 'Limited Liability Company (LTD)',
        'description': 'Full company registered with CAC',
        'taxes': ['CIT (30% of profit, 0% for first ₦25M profit if turnover ≤ ₦25M)', 'VAT (if turnover > ₦25M/yr)', 'Withholding Tax (as agent)', 'Development Levy (1%)', 'PAYE on employee salaries', 'Business Premises Reg', 'Stamp Duties'],
        'paye_applies': False,
        'cit_applies': True,
        'vat_applies': False,
        'vat_mandatory': False,
        'withholding_applies': True,
        'dev_levy_applies': True,
        'business_premises_applies': True,
        'stamp_duties_applies': True,
        'minimum_tax_applies': False,
    },
}


# ---- Core computation functions ----

def compute_paye(taxable_income: Decimal) -> dict:
    if taxable_income <= 0:
        return {'tax': Decimal('0'), 'effective_rate': Decimal('0'), 'breakdown': [], 'taxable_income': Decimal('0')}
    remaining = taxable_income
    total_tax = Decimal('0')
    breakdown = []
    cumulative = Decimal('0')
    for bracket_limit, rate in PAYE_BRACKETS:
        if bracket_limit == 0:
            if remaining > 0:
                tax_on_bracket = (remaining * rate).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
                total_tax += tax_on_bracket
                breakdown.append({'bracket': f'Above ₦{cumulative:,}', 'amount': remaining, 'rate': rate * 100, 'tax': tax_on_bracket})
            break
        if remaining <= 0:
            break
        use_amount = min(remaining, bracket_limit)
        tax_on_bracket = (use_amount * rate).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
        total_tax += tax_on_bracket
        lower = cumulative
        cumulative += bracket_limit
        breakdown.append({'bracket': f'₦{lower:,} - ₦{cumulative:,}', 'amount': use_amount, 'rate': rate * 100, 'tax': tax_on_bracket})
        remaining -= use_amount
    effective_rate = (total_tax / taxable_income * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if taxable_income > 0 else Decimal('0')
    return {'tax': total_tax, 'effective_rate': effective_rate, 'breakdown': breakdown, 'taxable_income': taxable_income}


def compute_tax_for_individual(gross_annual_income: Decimal, lang: str = 'english') -> dict:
    empty = {
        'gross_income': Decimal('0'), 'cra': Decimal('0'), 'pension': Decimal('0'),
        'nhf': Decimal('0'), 'nhis': Decimal('0'), 'total_relief': Decimal('0'),
        'taxable_income': Decimal('0'), 'paye': compute_paye(Decimal('0')),
        'monthly_tax': Decimal('0'), 'net_monthly': Decimal('0'), 'annual_tax': Decimal('0'),
        'development_levy': Decimal('0'), 'total_deductions': Decimal('0'),
        'applies_minimum_tax': False, 'minimum_tax': Decimal('0'),
        'what_this_means': '',
    }
    if gross_annual_income <= 0:
        return empty

    pension = (gross_annual_income * PENSION_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    nhf = min(gross_annual_income * NHF_RATE, NHF_MAX).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    nhis = NHIS_FLAT
    cra = max(CRA_BASE, gross_annual_income * Decimal('0.01'))
    total_relief = (cra + (gross_annual_income * ADDITIONAL_RELIEF) + pension + nhf + nhis).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    taxable_income = max(Decimal('0'), (gross_annual_income - total_relief).quantize(Decimal('0'), rounding=ROUND_HALF_UP))

    paye_result = compute_paye(taxable_income)
    annual_tax = paye_result['tax']

    # Minimum tax: if chargeable income ≤ ₦360,000, pay 1% of gross
    applies_minimum_tax = gross_annual_income <= MINIMUM_TAX_INCOME_CAP and gross_annual_income > 0
    minimum_tax = (gross_annual_income * MINIMUM_TAX_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP) if applies_minimum_tax else Decimal('0')
    if applies_minimum_tax and minimum_tax > annual_tax:
        annual_tax = minimum_tax

    total_deductions = annual_tax
    monthly_tax = (total_deductions / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    net_monthly = ((gross_annual_income / 12) - monthly_tax).quantize(Decimal('0'), rounding=ROUND_HALF_UP)

    # Plain-language summary
    if applies_minimum_tax:
        what_this_means = tr(lang,
            f'Your income dey below ₦360,000/yr, so you pay minimum tax of 1% (₦{minimum_tax:,}/yr). No PAYE brackets apply.',
            f'Your income is below ₦360,000/yr, so you pay a minimum tax of 1% (₦{minimum_tax:,}/yr). No PAYE brackets apply.')
    elif annual_tax == 0:
        what_this_means = tr(lang,
            f'Your total relief of ₦{total_relief:,} don cover your full income. You pay ₦0 personal income tax — within your tax-free threshold.',
            f'Your total relief of ₦{total_relief:,} covers your full income. You pay ₦0 personal income tax — you are within your tax-free threshold.')
    else:
        eff = paye_result['effective_rate']
        what_this_means = tr(lang,
            f'You go pay {eff:.1f}% of your income as personal income tax (₦{annual_tax:,}/yr or ₦{monthly_tax:,}/mo).',
            f'You will pay {eff:.1f}% of your income as personal income tax (₦{annual_tax:,}/yr or ₦{monthly_tax:,}/mo).')

    return {
        'gross_income': gross_annual_income,
        'cra': cra, 'pension': pension, 'nhf': nhf, 'nhis': nhis,
        'total_relief': total_relief, 'taxable_income': taxable_income,
        'paye': paye_result, 'monthly_tax': monthly_tax, 'net_monthly': net_monthly,
        'annual_tax': annual_tax, 'development_levy': Decimal('0'),
        'total_deductions': total_deductions,
        'applies_minimum_tax': applies_minimum_tax, 'minimum_tax': minimum_tax,
        'what_this_means': what_this_means,
    }


def compute_vat(annual_revenue: Decimal, is_mandatory: bool = False, lang: str = 'english') -> dict:
    if annual_revenue <= 0:
        return {'annual': Decimal('0'), 'monthly': Decimal('0'), 'applies': False, 'threshold_note': ''}
    is_above_threshold = annual_revenue > VAT_THRESHOLD
    applies = is_mandatory or is_above_threshold

    if not applies and not is_mandatory:
        remaining = VAT_THRESHOLD - annual_revenue
        return {
            'annual': Decimal('0'), 'monthly': Decimal('0'),
            'applies': False,
            'threshold_note': tr(lang,
                f'Your turnover (₦{annual_revenue:,}/yr) dey below ₦25M. VAT registration is voluntary — you no need to charge or remit VAT. If you register voluntarily, you fit claim input VAT on your purchases.',
                f'Your turnover (₦{annual_revenue:,}/yr) is below ₦25M. VAT registration is voluntary — you do not need to charge or remit VAT. If you register voluntarily, you can claim input VAT on your purchases.'),
        }

    vat_annual = (annual_revenue * VAT_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    vat_monthly = (vat_annual / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    return {
        'annual': vat_annual,
        'monthly': vat_monthly,
        'applies': True,
        'threshold_note': tr(lang,
            f'Your turnover dey {"above" if is_above_threshold else "at"} ₦25M threshold. You must register for VAT, charge 7.5% on taxable supplies, file monthly returns by 21st, and remit VAT collected minus input VAT.',
            f'Your turnover is {"above" if is_above_threshold else "at"} the ₦25M threshold. You must register for VAT, charge 7.5% on taxable supplies, file monthly returns by the 21st, and remit VAT collected minus input VAT.'),
    }


def compute_cits(annual_profit: Decimal, annual_revenue: Decimal, lang: str = 'english') -> dict:
    if annual_profit <= 0:
        return {'annual': Decimal('0'), 'monthly': Decimal('0'), 'applies': False, 'what_this_means': 'No profit — no CIT to pay.'}

    is_small = annual_revenue <= SMALL_CO_THRESHOLD
    is_medium = not is_small and annual_revenue <= MEDIUM_CO_THRESHOLD

    if is_small:
        taxable_profit = max(Decimal('0'), annual_profit - SMALL_CO_THRESHOLD)
        cits = (taxable_profit * CITS_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
        if cits == 0:
            return {
                'annual': Decimal('0'), 'monthly': Decimal('0'),
                'applies': True,
                'what_this_means': tr(lang,
                    f'Your business turnover (₦{annual_revenue:,}/yr) dey within ₦25M small company threshold. First ₦25M of profit na 0% CIT. You dey in the small company tax-free band.',
                    f'Your business turnover (₦{annual_revenue:,}/yr) is within the ₦25M small company threshold. The first ₦25M of profit is taxed at 0% CIT. You are in the small company tax-free band.'),
            }
    elif is_medium:
        first_tier = min(annual_profit, SMALL_CO_THRESHOLD)
        second_tier = max(Decimal('0'), annual_profit - SMALL_CO_THRESHOLD)
        cits = (
            (first_tier * CITS_MEDIUM_RATE) +
            (second_tier * CITS_RATE)
        ).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
        return {
            'annual': cits,
            'monthly': (cits / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP),
            'applies': True,
            'what_this_means': f'Medium company (turnover ₦{annual_revenue:,}/yr). First ₦25M profit taxed at 20% = ₦{(first_tier * CITS_MEDIUM_RATE).quantize(Decimal("0"), rounding=ROUND_HALF_UP):,}, remaining at 30% = ₦{(second_tier * CITS_RATE).quantize(Decimal("0"), rounding=ROUND_HALF_UP):,}. Total CIT = ₦{cits:,}/yr.',
        }
    else:
        cits = (annual_profit * CITS_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP)

    cits_monthly = (cits / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    return {
        'annual': cits,
        'monthly': cits_monthly,
        'applies': True,
        'what_this_means': tr(lang,
            f'Your profit for tax na ₦{annual_profit:,}/yr. Apply 30% CIT = ₦{cits:,}/yr. Make sure you file quarterly estimated payments.',
            f'Your taxable profit is ₦{annual_profit:,}/yr. Apply 30% CIT = ₦{cits:,}/yr. Make sure you file quarterly estimated payments.'),
    }


def compute_withholding(annual_revenue: Decimal, is_company: bool = False, lang: str = 'english') -> dict:
    if annual_revenue <= 0:
        return {'annual': Decimal('0'), 'monthly': Decimal('0'), 'applies': False, 'what_this_means': ''}
    rate = WITHHOLDING_CORPORATE if is_company else WITHHOLDING_INDIVIDUAL
    wht = (annual_revenue * rate).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    wht_monthly = (wht / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    return {
        'annual': wht,
        'monthly': wht_monthly,
        'applies': True,
        'what_this_means': tr(lang,
            f'WHT is NOT an extra cost — na advance payment. When clients dey pay you, dem go deduct {rate*100:.0f}% as WHT and give you credit note. You use that credit to offset your final tax bill when filing. If you dey pay contractors, you must deduct and remit their WHT.',
            f'WHT is NOT an extra cost — it is an advance payment. When clients pay you, they deduct {rate*100:.0f}% as WHT and give you a credit note. You use that credit to offset your final tax bill when filing. If you pay contractors, you must deduct and remit their WHT.'),
    }


def compute_cgt(capital_gain: Decimal, lang: str = 'english') -> dict:
    if capital_gain <= 0:
        return {'annual': Decimal('0'), 'applies': False, 'what_this_means': 'No capital gains to tax.'}
    cgt = (capital_gain * CGT_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    return {
        'annual': cgt,
        'applies': True,
        'what_this_means': tr(lang,
            f'If you sell an asset (land, building, shares) wey appreciate, 10% of the profit (₦{cgt:,}) dey go as CGT. File within 3 months of sale.',
            f'If you sell an asset (land, building, shares) that has appreciated, 10% of the profit (₦{cgt:,}) goes to CGT. File within 3 months of the sale.'),
    }


def estimate_business_tax(monthly_revenue: Decimal, monthly_expenses: Decimal, lang: str = 'english') -> dict:
    annual_revenue = monthly_revenue * 12
    annual_expenses = monthly_expenses * 12
    annual_profit = max(Decimal('0'), annual_revenue - annual_expenses)
    vat = compute_vat(annual_revenue, lang=lang)
    cits = compute_cits(annual_profit, annual_revenue, lang=lang)
    withholding = compute_withholding(annual_revenue, lang=lang)
    total_tax = cits['annual']
    return {
        'annual_revenue': annual_revenue,
        'annual_expenses': annual_expenses,
        'annual_profit': annual_profit,
        'vat': vat,
        'cits': cits,
        'withholding': withholding,
        'total_tax': total_tax,
        'monthly_tax_burden': (total_tax / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP),
    }


PERIOD_MULTIPLIERS = {
    'weekly': {'to_monthly': Decimal('4.33'), 'label': 'per week', 'label_short': '/wk', 'periods_per_year': 52},
    'monthly': {'to_monthly': Decimal('1'), 'label': 'per month', 'label_short': '/mo', 'periods_per_year': 12},
    'yearly': {'to_monthly': Decimal('1') / 12, 'label': 'per year', 'label_short': '/yr', 'periods_per_year': 1},
}


def normalize_to_monthly(amount: Decimal, period: str) -> Decimal:
    mult = PERIOD_MULTIPLIERS.get(period, PERIOD_MULTIPLIERS['monthly'])['to_monthly']
    return (amount * mult).quantize(Decimal('0'), rounding=ROUND_HALF_UP)


def compute_business_fees(monthly_revenue: Decimal, lang: str = 'english') -> dict:
    if monthly_revenue <= 0:
        return {
            'monthly_fees': Decimal('0'),
            'annual_fees': Decimal('0'),
            'breakdown': [],
            'what_this_means': 'No business fees based on current revenue.',
        }

    fees = []

    # Bank account maintenance (varies by bank, avg ₦100/mo for most biz accounts)
    acct_fee = Decimal('100')
    fees.append({'name': 'Bank Account Maintenance', 'monthly': acct_fee, 'annual': acct_fee * 12})

    # Stamp duty on transfers > ₦10k (₦50 per transfer)
    # Assume avg number of transfers based on revenue
    monthly_transfers = max(1, ceil(float(monthly_revenue) / 50000))
    stamp_duty_monthly = monthly_transfers * STAMP_DUTY_FLAT
    fees.append({'name': f'Stamp Duty (~{monthly_transfers} transfers/mo @ ₦50)', 'monthly': Decimal(str(stamp_duty_monthly)), 'annual': Decimal(str(stamp_duty_monthly * 12))})

    # POS machine rental (if business takes card payments)
    pos_fee = Decimal('3500')  # Monthly POS rental average
    fees.append({'name': 'POS Machine Rental (optional)', 'monthly': pos_fee, 'annual': pos_fee * 12})

    # POS transaction fees (0.5% - 1% of card transactions)
    # Assume 40% of revenue is card/transfer
    card_revenue = monthly_revenue * Decimal('0.4')
    pos_txn_fee = (card_revenue * Decimal('0.0075')).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    if pos_txn_fee > 0:
        fees.append({'name': 'POS/Transfer Processing (0.75% of card payments)', 'monthly': pos_txn_fee, 'annual': (pos_txn_fee * 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)})

    # CAC annual return filing (for registered businesses)
    cac_annual = Decimal('10000')  # Annual return filing fee
    cac_monthly = (cac_annual / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    fees.append({'name': 'CAC Annual Return Filing', 'monthly': cac_monthly, 'annual': cac_annual})

    # Business insurance (optional, but recommended)
    insurance_annual = Decimal('25000')
    insurance_monthly = (insurance_annual / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    fees.append({'name': 'Business Insurance (recommended)', 'monthly': insurance_monthly, 'annual': insurance_annual})

    total_monthly = sum((f['monthly'] for f in fees), Decimal('0'))
    total_annual = sum((f['annual'] for f in fees), Decimal('0'))

    advices = []
    if total_monthly > 0:
        advices.append(tr(lang,
            f'₦{total_monthly:,.0f}/mo go on business fees — budget for am.',
            f'₦{total_monthly:,.0f}/mo goes on business fees — budget for it.'))
        if pos_txn_fee > Decimal('2000'):
            advices.append(tr(lang,
                'Your POS/transfer fees dey high. Consider negotiating your processing rate or encouraging cash payments.',
                'Your POS/transfer fees are high. Consider negotiating your processing rate or encouraging cash payments.'))
        if monthly_revenue > Decimal('1000000'):
            advices.append(tr(lang,
                'As your revenue dey grow, negotiate better bank charges and POS rates.',
                'As your revenue grows, negotiate better bank charges and POS rates.'))

    return {
        'monthly_fees': total_monthly,
        'annual_fees': total_annual,
        'breakdown': fees,
        'advices': advices,
        'what_this_means': (tr(lang,
            f'Business fees of ₦{total_monthly:,.0f}/mo (₦{total_annual:,.0f}/yr) dey reduce your profit.',
            f'Business fees of ₦{total_monthly:,.0f}/mo (₦{total_annual:,.0f}/yr) reduce your profit.') + ' ').join(' ' if advices else ''),
    }


def compute_all_taxes(monthly_income: Decimal, monthly_expenses: Decimal,
                      capital_gain: Decimal = Decimal('0'),
                      business_type: str = 'individual_freelancer',
                      period: str = 'monthly',
                      lang: str = 'english') -> dict:
    monthly_income = normalize_to_monthly(monthly_income, period)
    monthly_expenses = normalize_to_monthly(monthly_expenses, period)
    annual_income = monthly_income * 12
    individual = compute_tax_for_individual(annual_income, lang=lang)
    business = estimate_business_tax(monthly_income, monthly_expenses, lang=lang)
    cgt = compute_cgt(capital_gain, lang=lang)
    stamp_duties = (annual_income * STAMP_DUTY_PCT).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    business_premises = BUSINESS_PREMISES_FEE
    business_fees = compute_business_fees(monthly_income, lang=lang)

    bt = BUSINESS_TYPES.get(business_type, BUSINESS_TYPES['individual_freelancer'])

    applicable = []

    HOW_TO_PAY = {
        'paye': {
            'steps': ['1. Go to TaxPro Max (taxpromax.firs.gov.ng) or your State IRS office',
                      '2. File self-assessment return before March 31',
                      '3. Generate payment invoice on Remita (remita.net)',
                      '4. Pay at any bank or online — use the Remita Retrieval Reference (RRR)',
                      '5. Keep your payment receipt and file annual return'],
            'channel': 'Remita or State IRS office',
            'pay_online': 'https://www.remita.net',
            'file_online': 'https://taxpromax.firs.gov.ng',
        },
        'vat': {
            'steps': ['1. Log in to TaxPro Max (taxpromax.firs.gov.ng)',
                      '2. Click "File VAT Return" — enter output VAT and input VAT',
                      '3. Pay the difference (output − input) on or before 14th of next month',
                      '4. Use Remita to generate payment reference and pay at any bank',
                      '5. Download your filing receipt for records'],
            'channel': 'TaxPro Max + Remita',
            'pay_online': 'https://www.remita.net',
            'file_online': 'https://taxpromax.firs.gov.ng',
        },
        'cit': {
            'steps': ['1. Prepare your audited financial statements',
                      '2. Compute taxable profit and file on TaxPro Max',
                      '3. Pay estimated CIT quarterly (March, June, Sept, Dec) via Remita',
                      '4. File annual return within 6 months of your accounting year-end',
                      '5. Pay any balancing amount with your annual return'],
            'channel': 'TaxPro Max + Remita',
            'pay_online': 'https://www.remita.net',
            'file_online': 'https://taxpromax.firs.gov.ng',
        },
        'wht': {
            'steps': ['1. When you pay a contractor/supplier, deduct the WHT percentage',
                      '2. Log in to TaxPro Max and file WHT return within 21 days',
                      '3. Remit the deducted amount via Remita',
                      '4. Issue WHT credit note to the person you deducted from',
                      '5. Give them the certificate so they can claim it against their own tax'],
            'steps_pidgin': ['1. When you pay a contractor/supplier, deduct the WHT percentage',
                             '2. Log in to TaxPro Max and file WHT return within 21 days',
                             '3. Remit the deducted amount via Remita',
                             '4. Issue WHT credit note to the person you deducted from',
                             '5. Give them the certificate so dem fit claim am against their tax'],
            'channel': 'TaxPro Max + Remita',
            'pay_online': 'https://www.remita.net',
            'file_online': 'https://taxpromax.firs.gov.ng',
        },
        'cgt': {
            'steps': ['1. Calculate your chargeable gain (selling price − cost − improvements)',
                      '2. File CGT return within 3 months of selling the asset',
                      '3. Pay 10% of the gain via Remita',
                      '4. Obtain Capital Gains Tax Clearance Certificate'],
            'channel': 'Remita or FIRS office',
            'pay_online': 'https://www.remita.net',
            'file_online': 'https://taxpromax.firs.gov.ng',
        },
        'dev_levy': {
            'steps': ['1. Development Levy is computed and paid alongside your CIT',
                      '2. File your CIT return — the levy calculation is included automatically',
                      '3. Pay both CIT and Development Levy together via Remita',
                      '4. No separate filing needed'],
            'steps_pidgin': ['1. Development Levy dey computed and paid alongside your CIT',
                             '2. File your CIT return — the levy calculation dey included automatically',
                             '3. Pay both CIT and Development Levy together via Remita',
                             '4. No separate filing needed'],
            'channel': 'Same as CIT — Remita',
            'pay_online': 'https://www.remita.net',
            'file_online': 'https://taxpromax.firs.gov.ng',
        },
        'stamp_duties': {
            'steps': ['1. No action needed for bank transfers — the bank deducts it automatically',
                      '2. For contracts and legal documents, buy stamp duty at FIRS office',
                      '3. Affix the stamp to the document before signing'],
            'steps_pidgin': ['1. No action needed for bank transfers — bank dey deduct am automatic',
                             '2. For contracts and legal documents, buy stamp duty at FIRS office',
                             '3. Affix the stamp to the document before signing'],
            'channel': 'Automatic bank deduction / FIRS Stamp Duty office',
            'pay_online': '',
            'file_online': '',
        },
        'business_premises': {
            'steps': ['1. Visit your Local Government Council office',
                      '2. Fill Business Premises Registration form',
                      '3. Show proof of business address',
                      '4. Pay the registration fee (₦5,000 – ₦25,000 depending on location)',
                      '5. Collect your certificate and display it at your shop'],
            'steps_pidgin': ['1. Visit your Local Government Council office',
                             '2. Fill Business Premises Registration form',
                             '3. Show proof of business address',
                             '4. Pay the registration fee (₦5,000 – ₦25,000 depending on location)',
                             '5. Collect your certificate and display am for your shop'],
            'channel': 'Local Government Council office',
            'pay_online': '',
            'file_online': '',
        },
    }

    def steps_for(htp):
        return htp.get('steps_pidgin', htp['steps']) if lang == 'pidgin' else htp['steps']

    def get_how_to_pay(tax_name):
        for key, info in HOW_TO_PAY.items():
            if key in tax_name.lower().replace(' ', '_'):
                return info
        return HOW_TO_PAY.get('paye', {'steps': ['Contact FIRS or your tax consultant'], 'channel': 'FIRS', 'pay_online': '', 'file_online': ''})

    # PAYE
    if bt['paye_applies'] and individual['annual_tax'] > 0:
        if individual['applies_minimum_tax']:
            paye_note = 'Minimum tax (1% of gross income)'
        else:
            paye_note = f'After relief of ₦{individual["total_relief"]:,}'
        htp = HOW_TO_PAY['paye']
        applicable.append({
            'name': 'Personal Income Tax (PAYE/self-assessment)',
            'annual': individual['annual_tax'],
            'monthly': individual['monthly_tax'],
            'schedule': 'Self-employed: file self-assessment by Mar 31 each year. Employed: employer deducts monthly.',
            'plain': f'{paye_note}. Actual rate: {individual["paye"]["effective_rate"]}%.',
            'tip': tr(lang,
                'Set aside monthly money for your tax. If you dey employed, check your payslip to confirm deductions.',
                'Set aside money for your tax every month. If you are employed, check your payslip to confirm deductions.'),
            'reference_url': 'https://www.firs.gov.ng/Tax-Management/Personal-Income-Tax',
            'how_to_pay_steps': steps_for(htp),
            'channel': htp['channel'],
            'pay_online': htp['pay_online'],
            'file_online': htp['file_online'],
        })

    # Development Levy — 4% of assessable profit (NTA 2025)
    if bt['dev_levy_applies']:
        annual_profit = business['annual_profit']
        annual_revenue_for_dev = annual_income
        is_small_co_dev = annual_revenue_for_dev <= SMALL_CO_THRESHOLD
        if not is_small_co_dev and annual_profit > 0:
            dev_levy = (annual_profit * DEV_LEVY_RATE).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
            htp = HOW_TO_PAY['dev_levy']
            applicable.append({
                'name': 'Development Levy (4% of assessable profit)',
                'annual': dev_levy,
                'monthly': (dev_levy / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP),
                'schedule': 'Alongside CIT — annually.',
                'plain': f'4% of your assessable profit (₦{annual_profit:,}) goes to Development Levy. Replaces old TET, NASENI, NITDA levies.',
                'tip': tr(lang,
                    'This one dey compute as part of your CIT filing. NTA 2025 increased am from 1% to 4%.',
                    'This is computed as part of your CIT filing. NTA 2025 increased it from 1% to 4%.'),
                'reference_url': 'https://www.firs.gov.ng/Tax-Management/Company-Income-Tax',
                'how_to_pay_steps': steps_for(htp),
                'channel': htp['channel'],
                'pay_online': htp['pay_online'],
                'file_online': htp['file_online'],
            })
        else:
            dev_levy = Decimal('0')
    else:
        dev_levy = Decimal('0')

    # VAT
    vat_threshold_note = ''
    if bt.get('vat_mandatory', False):
        vat_result = compute_vat(annual_income, is_mandatory=True, lang=lang)
    else:
        vat_result = compute_vat(annual_income, lang=lang)
    if vat_result['annual'] > 0:
        htp = HOW_TO_PAY['vat']
        applicable.append({
            'name': 'VAT (7.5%)',
            'annual': vat_result['annual'],
            'monthly': vat_result['monthly'],
            'schedule': 'Monthly — file by 14th of following month (NTA 2025).',
            'plain': tr(lang,
                'You charge 7.5% on wetin you sell, minus 7.5% on wetin you buy. Pay the difference to FIRS.',
                'You charge 7.5% on what you sell, minus 7.5% on what you buy. Pay the difference to FIRS.'),
            'tip': vat_result.get('threshold_note', ''),
            'reference_url': 'https://www.firs.gov.ng/Tax-Management/Value-Added-Tax-(VAT)',
            'how_to_pay_steps': steps_for(htp),
            'channel': htp['channel'],
            'pay_online': htp['pay_online'],
            'file_online': htp['file_online'],
        })
    if not vat_result['applies'] and vat_result.get('threshold_note'):
        vat_threshold_note = vat_result['threshold_note']

    # CIT
    if bt['cit_applies']:
        cit = business['cits']
        if cit['annual'] > 0 or cit['applies']:
            htp = HOW_TO_PAY['cit']
            applicable.append({
                'name': 'Company Income Tax (CIT)',
                'annual': cit['annual'],
                'monthly': cit['monthly'],
                'schedule': 'Annually — 6 months after year-end. Pay estimated tax quarterly.',
                'plain': cit.get('what_this_means', f'30% of taxable profit.'),
                'tip': 'File quarterly estimated CIT payments (March, June, Sept, Dec) to avoid large year-end bill.',
                'reference_url': 'https://www.firs.gov.ng/Tax-Management/Company-Income-Tax',
                'how_to_pay_steps': steps_for(htp),
                'channel': htp['channel'],
                'pay_online': htp['pay_online'],
                'file_online': htp['file_online'],
            })

    # Withholding Tax
    if bt['withholding_applies']:
        wht = business['withholding']
        htp = HOW_TO_PAY['wht']
        applicable.append({
            'name': 'Withholding Tax (as agent)',
            'annual': wht['annual'],
            'monthly': wht['monthly'],
            'schedule': 'Monthly — remit within 21 days.',
            'plain': tr(lang,
                wht.get('what_this_means', 'You dey collect and pass am to FIRS. No be your money.'),
                wht.get('what_this_means', 'You collect it and pass it to FIRS. It is not your money.')),
            'tip': tr(lang,
                'Issue WHT credit notes to people wey you deduct from. Dem go use am to pay their own tax. WHT rates change by transaction type per NTA 2025.',
                'Issue WHT credit notes to the people you deduct from. They will use them to pay their own tax. WHT rates change by transaction type under NTA 2025.'),
            'reference_url': 'https://www.firs.gov.ng/Tax-Management/Withholding-Tax',
            'how_to_pay_steps': steps_for(htp),
            'channel': htp['channel'],
            'pay_online': htp['pay_online'],
            'file_online': htp['file_online'],
        })

    # Capital Gains Tax
    if cgt['annual'] > 0:
        htp = HOW_TO_PAY['cgt']
        applicable.append({
            'name': 'Capital Gains Tax (10%)',
            'annual': cgt['annual'],
            'monthly': cgt['annual'],
            'schedule': 'Within 3 months of selling the asset.',
            'plain': cgt['what_this_means'],
            'tip': tr(lang,
                'Only pay this one if you actually sell an asset wey gain value. Small companies exempt under NTA 2025.',
                'Only pay this if you actually sell an asset that gained value. Small companies are exempt under NTA 2025.'),
            'reference_url': 'https://www.firs.gov.ng/Tax-Management/Capital-Gains-Tax',
            'how_to_pay_steps': steps_for(htp),
            'channel': htp['channel'],
            'pay_online': htp['pay_online'],
            'file_online': htp['file_online'],
        })

    # Stamp Duties
    if bt['stamp_duties_applies'] and stamp_duties > 0:
        htp = HOW_TO_PAY['stamp_duties']
        applicable.append({
            'name': 'Stamp Duties',
            'annual': stamp_duties,
            'monthly': (stamp_duties / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP),
            'schedule': 'Per transaction — auto on bank transfers.',
            'plain': tr(lang,
                'Bank dey deduct ₦50 on transfers above ₦10,000. Also 0.75% on some electronic transactions.',
                'The bank deducts ₦50 on transfers above ₦10,000. Also 0.75% on some electronic transactions.'),
            'tip': tr(lang,
                'No extra filing needed — bank dey do am automatic.',
                'No extra filing needed — the bank does it automatically.'),
            'reference_url': 'https://www.firs.gov.ng/Tax-Management/Stamp-Duties',
            'how_to_pay_steps': steps_for(htp),
            'channel': htp['channel'],
            'pay_online': htp['pay_online'],
            'file_online': htp['file_online'],
        })

    # Business Premises Reg
    if bt['business_premises_applies']:
        htp = HOW_TO_PAY['business_premises']
        applicable.append({
            'name': 'Business Premises Registration',
            'annual': business_premises,
            'monthly': (business_premises / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP),
            'schedule': 'Annually — at Local Government.',
            'plain': 'Yearly registration fee for your business location. Go your Local Government office.',
            'tip': 'Register every year and display the certificate for your shop.',
            'reference_url': 'https://www.firs.gov.ng',
            'how_to_pay_steps': steps_for(htp),
            'channel': htp['channel'],
            'pay_online': htp['pay_online'],
            'file_online': htp['file_online'],
        })

    total_applicable = sum((t['annual'] for t in applicable), Decimal('0'))
    set_aside_monthly = (total_applicable / 12).quantize(Decimal('0'), rounding=ROUND_HALF_UP)
    net_after_taxes = (monthly_income - set_aside_monthly).quantize(Decimal('0'), rounding=ROUND_HALF_UP)

    # Build summary
    if total_applicable == 0:
        summary_message = tr(lang,
            f'As a {bt["label"].lower()}, you dey pay ₦0 in taxes based on your current income.',
            f'As a {bt["label"].lower()}, you pay ₦0 in taxes based on your current income.')
        what_this_means_summary = tr(lang,
            'No tax to pay for now. Keep tracking your income — if e grow, your obligations go change.',
            'No tax to pay for now. Keep tracking your income — if it grows, your obligations will change.')
    else:
        pct = (total_applicable / annual_income * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if annual_income > 0 else Decimal('0')
        summary_message = f'As a {bt["label"].lower()}, you need to pay ₦{total_applicable:,.0f} this year — set aside ₦{set_aside_monthly:,.0f} every month.'
        what_this_means_summary = f'{pct:.1f}% of your income goes to taxes. You take home ₦{net_after_taxes:,.0f}/mo after all tax deductions.'

    grand_total = total_applicable + business_fees['annual_fees']
    grand_monthly = set_aside_monthly + business_fees['monthly_fees']
    net_after_everything = (monthly_income - grand_monthly).quantize(Decimal('0'), rounding=ROUND_HALF_UP)

    return {
        'individual': individual,
        'business': business,
        'business_fees': business_fees,
        'capital_gains_tax': cgt['annual'],
        'stamp_duties': stamp_duties,
        'business_premises_reg': business_premises,
        'total_all_taxes': total_applicable,
        'monthly_all_taxes': set_aside_monthly,
        'net_after_all_taxes': net_after_taxes,
        'grand_total_fees_and_taxes': grand_total,
        'grand_total_monthly': grand_monthly,
        'net_after_everything': net_after_everything,
        'income_after_tax_pct': ((net_after_taxes / monthly_income) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if monthly_income > 0 else Decimal('0'),
        'total_tax_burden_pct': ((total_applicable / annual_income) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if annual_income > 0 else Decimal('0'),
        'total_fee_burden_pct': ((business_fees['annual_fees'] / annual_income) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if annual_income > 0 else Decimal('0'),
        'business_type': bt['label'],
        'business_type_key': business_type,
        'applicable_taxes': applicable,
        'summary_message': summary_message,
        'what_this_means_summary': what_this_means_summary,
        'set_aside_monthly': set_aside_monthly,
        'payment_schedule': 'Monthly' if any(t['schedule'].startswith('Monthly') for t in applicable) else 'Annually',
        'vat_threshold_note': vat_threshold_note,
        'period': period,
        'period_label': PERIOD_MULTIPLIERS.get(period, PERIOD_MULTIPLIERS['monthly'])['label'],
        'period_label_short': PERIOD_MULTIPLIERS.get(period, PERIOD_MULTIPLIERS['monthly'])['label_short'],
        'reference_links': {
            'firs': 'https://www.firs.gov.ng',
            'taxpro_max': 'https://taxpromax.firs.gov.ng',
            'remita': 'https://www.remita.net',
            'jtb_tin': 'https://tinverification.jtb.gov.ng',
            'cac': 'https://www.cac.gov.ng',
            'firs_epayment': 'https://epayment.firs.gov.ng',
        },
    }
