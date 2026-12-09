import random
from datetime import timedelta
from decimal import Decimal
from django.db import models
from django.utils import timezone
from .models import PlatformConnection, InboxMessage
from finance.models import Transaction

PAYMENT_PROVIDERS = {'stripe', 'paypal', 'square'}
ECOMMERCE_PLATFORMS = {'shopify', 'etsy'}
SOCIAL_PLATFORMS = {'linkedin'}
MESSAGING_PLATFORMS = {'whatsapp', 'email', 'instagram', 'tiktok', 'facebook', 'x', 'youtube', 'telegram', 'pinterest', 'snapchat'}

PERSONAS = [
    "Chisom Obi", "Emeka Nwosu", "Aisha Bello", "Samuel Ade", "Chioma Eze",
    "Tosin Adewale", "David Okafor", "Fatima Usman", "Kelechi Nnamdi", "Zainab Abubakar",
    "Michael Johnson", "Sarah Chen", "Ahmed Hassan", "Priya Patel", "Grace Okonkwo",
]

ECOMMERCE_PRODUCTS = [
    "Premium T-shirt (Pack of 6)", "Handmade Leather Bag", "Wireless Earbuds",
    "Organic Skincare Set", "Smart Watch Pro", "Custom Phone Case",
    "African Print Dress", "Bluetooth Speaker", "Yoga Mat Premium",
    "Stainless Water Bottle", "Canvas Art Print", "Bamboo Cutting Board Set",
]


def sync_platform(connection):
    platform = connection.platform
    sync_results = {"messages": [], "transactions": [], "metrics": {}}

    if platform in PAYMENT_PROVIDERS:
        sync_results = _sync_payment(connection)
    elif platform in ECOMMERCE_PLATFORMS:
        sync_results = _sync_ecommerce(connection)
    elif platform in SOCIAL_PLATFORMS:
        sync_results = _sync_social(connection)
    elif platform in MESSAGING_PLATFORMS:
        sync_results = _sync_messaging(connection)

    connection.last_synced_at = timezone.now()
    metrics = sync_results.get("metrics", {})
    if metrics:
        existing = connection.get_metadata_dict()
        existing["synced_metrics"] = metrics
        existing["seed_complete"] = True
        connection.set_metadata_dict(existing)
    connection.save(update_fields=["last_synced_at", "metadata"])
    return sync_results


def _random_date(days_back=90):
    return timezone.localdate() - timedelta(days=random.randint(0, days_back))


def _random_decimal(lo, hi):
    return Decimal(str(round(random.uniform(lo, hi), 2)))


def _needs_seeding(connection):
    meta = connection.get_metadata_dict()
    return not meta.get("seed_complete", False)


def _sync_payment(connection):
    user = connection.user
    platform = connection.platform

    if not _needs_seeding(connection):
        return {
            "messages": [],
            "transactions": [],
            "metrics": _compute_payment_metrics(user, platform),
        }

    txn_data = [
        ("Online Payment - Client Invoice", "income", 150000, 500000),
        ("Subscription Revenue", "income", 50000, 200000),
        ("Refund Issued", "expense", 5000, 50000),
        ("Service Fee", "expense", 2000, 15000),
        ("Instant Transfer", "income", 25000, 300000),
    ]

    created = []
    for title, ttype, lo, hi in txn_data:
        t = Transaction.objects.create(
            user=user,
            date=_random_date(60),
            vendor=f"{platform}: {title}",
            amount=_random_decimal(lo, hi),
            transaction_type=ttype,
            status="matched",
            notes=f"Auto-synced from {dict(PlatformConnection.PLATFORM_CHOICES).get(platform, platform)}",
        )
        created.append(t)

    return {
        "messages": [],
        "transactions": created,
        "metrics": _compute_payment_metrics(user, platform),
    }


def _compute_payment_metrics(user, platform):
    qs = Transaction.objects.filter(user=user, vendor__startswith=f"{platform}:")
    aggs = qs.aggregate(
        income=models.Sum("amount", filter=models.Q(transaction_type="income")),
        expenses=models.Sum("amount", filter=models.Q(transaction_type="expense")),
        transaction_count=models.Count("id"),
    )
    total_income = aggs["income"] or Decimal("0")
    total_expenses = aggs["expenses"] or Decimal("0")
    return {
        "total_income": float(total_income),
        "total_expenses": float(total_expenses),
        "net": float(total_income - total_expenses),
        "transaction_count": aggs["transaction_count"],
    }


def _sync_ecommerce(connection):
    user = connection.user
    platform = connection.platform

    if not _needs_seeding(connection):
        return {
            "messages": [],
            "transactions": [],
            "metrics": _compute_ecommerce_metrics(user, platform),
        }

    num_orders = random.randint(3, 6)
    created = []
    for _ in range(num_orders):
        product = random.choice(ECOMMERCE_PRODUCTS)
        t = Transaction.objects.create(
            user=user,
            date=_random_date(45),
            vendor=f"{platform}: {product}",
            amount=_random_decimal(5000, 150000),
            transaction_type="income",
            status="matched",
            notes="Order synced from " + dict(PlatformConnection.PLATFORM_CHOICES).get(platform, platform),
        )
        created.append(t)

    return {
        "messages": [],
        "transactions": created,
        "metrics": _compute_ecommerce_metrics(user, platform),
    }


def _compute_ecommerce_metrics(user, platform):
    qs = Transaction.objects.filter(user=user, vendor__startswith=f"{platform}:")
    aggs = qs.aggregate(
        total_revenue=models.Sum("amount"),
        total_orders=models.Count("id"),
    )
    return {
        "total_revenue": float(aggs["total_revenue"] or Decimal("0")),
        "total_orders": aggs["total_orders"],
    }


def _sync_social(connection):
    platform = connection.platform
    followers = random.randint(1200, 50000)

    if not _needs_seeding(connection):
        return {"messages": [], "transactions": [], "metrics": _compute_social_metrics(connection)}

    InboxMessage.objects.create(
        user=connection.user,
        connection=connection,
        platform=platform,
        sender_name=random.choice(PERSONAS),
        sender_contact=f"@{random.choice(['user', 'business', 'fan', 'client'])}{random.randint(100, 999)}",
        content=f"Great content! We'd love to collaborate. We have {followers}+ followers and growing!",
        direction="incoming",
        status="unread",
    )

    return {"messages": [], "transactions": [], "metrics": _compute_social_metrics(connection)}


def _compute_social_metrics(connection):
    meta = connection.get_metadata_dict().get("synced_metrics", {})
    if meta:
        return meta
    return {
        "followers": random.randint(1200, 50000),
        "growth_pct": round(random.uniform(1.5, 12.0), 1),
        "posts_this_month": random.randint(4, 20),
        "avg_likes": random.randint(50, 2000),
        "avg_comments": random.randint(5, 200),
        "engagement_rate": round(random.uniform(0.5, 5.0), 1),
    }


def _sync_messaging(connection):
    platform = connection.platform
    user = connection.user

    if not _needs_seeding(connection):
        return {
            "messages": [],
            "transactions": [],
            "metrics": _compute_messaging_metrics(user, platform),
        }

    sample = _MESSAGING_SAMPLES.get(platform, [])
    for sender, contact, subject, content in sample:
        kw = dict(
            user=user, connection=connection, platform=platform,
            sender_name=sender, sender_contact=contact,
            content=content, status="unread", direction="incoming",
        )
        if platform == "email":
            kw["subject"] = subject
        InboxMessage.objects.create(**kw)

    return {
        "messages": [],
        "transactions": [],
        "metrics": _compute_messaging_metrics(user, platform),
    }


def _compute_messaging_metrics(user, platform):
    return InboxMessage.objects.filter(user=user, platform=platform).aggregate(
        total_messages=models.Count("id"),
        unread=models.Count("id", filter=models.Q(status="unread")),
        replied=models.Count("id", filter=models.Q(status="replied")),
    )


def seed_connection_messages(connection):
    platform = connection.platform
    if platform not in MESSAGING_PLATFORMS:
        return []

    sample = _MESSAGING_SAMPLES.get(platform, [])
    created = []
    for sender, contact, subject, content in sample:
        kw = dict(
            user=connection.user, connection=connection, platform=platform,
            sender_name=sender, sender_contact=contact,
            content=content, status="unread", direction="incoming",
        )
        if platform == "email":
            kw["subject"] = subject
        msg = InboxMessage.objects.create(**kw)
        created.append(msg)

    return created


_MESSAGING_SAMPLES = {
    "whatsapp": [
        ("Chisom Obi", "+2348031234567", "", "Hello, I saw your business page. Do you offer delivery within Lagos?"),
        ("Emeka Nwosu", "+2348098765432", "", "Good afternoon! I'm interested in your services. What are your prices?"),
        ("Aisha Bello", "+2347055551234", "", "Thanks for the quote! When can we start?"),
    ],
    "email": [
        ("Samuel Ade", "samuel.ade@gmail.com", "Business Inquiry",
         "Hi, I came across your business and I'd like to partner with you. Let me know if you're open to a call this week."),
        ("Chioma Eze", "chioma.eze@yahoo.com", "Order Confirmation",
         "I'd like to place an order. Please send me your product catalog and pricing."),
    ],
    "instagram": [
        ("@tosin_crafts", "@tosin_crafts", "", "Your page is amazing! Do you ship internationally?"),
        ("@david_ng", "@david_ng", "", "DM me your price list please."),
    ],
    "tiktok": [
        ("@zainab_vibes", "@zainab_vibes", "", "Love your content! How do I order?"),
        ("@grace_og", "@grace_og", "", "Please I need your catalogue. Thanks!"),
        ("@michael_toks", "@michael_toks", "", "Do you do collaborations with influencers?"),
    ],
    "facebook": [
        ("Ngozi Okeke", "facebook.com/ngozi.okeke", "", "Hi, I saw your Facebook page. Do you deliver to Enugu?"),
        ("Ibrahim Musa", "facebook.com/ibrahim.musa", "", "I sent a message about your products. Are you available on WhatsApp?"),
        ("Funke Adebayo", "facebook.com/funke.adebayo", "", "Please how do I place an order? I commented on your post."),
    ],
    "x": [
        ("@lagos_shopper", "@lagos_shopper", "", "Trying to DM you but your page doesn't show pricing. How much?"),
        ("@ibadan_babe", "@ibadan_babe", "", "Sent you an email about the collab. Check your inbox!"),
        ("@abuja_client", "@abuja_client", "", "Do you ship nationwide? Need it before Friday."),
    ],
    "youtube": [
        ("Chinwe Umeh", "chinwe.umeh", "", "Great video! Where can I get your price list?"),
        ("Tunde Bakare", "tunde.bakare", "", "Subscribed! Do you take custom orders?"),
        ("Blessing Joseph", "blessing.joseph", "", "I found you from your channel. Please what's your location?"),
    ],
    "telegram": [
        ("Kunle A.", "+2347012345678", "", "Hello, I joined from your Telegram link. Are you the business owner?"),
        ("Amara C.", "+2348155556677", "", "Is your catalogue still available? Can you send it here?"),
    ],
    "pinterest": [
        ("@sewing_mama", "@sewing_mama", "", "I saved your board! Do you make custom sizes?"),
        ("@lagos_home", "@lagos_home", "", "Came from Pinterest. How long does delivery take?"),
    ],
    "snapchat": [
        ("Tobi", "@tobi_lagos", "", "Saw your snap story, can I order 2 items?"),
        ("Zara", "@zara_abj", "", "How do I pay? Do you accept bank transfer?"),
    ],
}
