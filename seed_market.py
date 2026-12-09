import random
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import datetime

from delivery.models import (
    Delivery,
    DeliveryRating,
    DeliveryTracking,
    HireRequest,
    SkillListing,
    SkillRating,
)

random.seed(42)

users = list(User.objects.order_by('id'))
u_admin = User.objects.get(username='admin')
u_irole = User.objects.get(username='iroledev')
u_brown = User.objects.get(username='brownrolls4@gmail.com')
u_test = User.objects.get(username='test')
u_manual = User.objects.get(username='manualtest')
u_manual2 = User.objects.get(username='manualtest2')
u_manual3 = User.objects.get(username='manualtest3')
u_daily = User.objects.get(username='dailycheck')

names = ['Chiamaka', 'Tunde', 'Aisha', 'Emeka', 'Funke', 'Kayode', 'Ngozi', 'Sodiq']

def display(u):
    if u.first_name:
        return u.first_name
    return names[u.id % len(names)]

DELIVERIES = [
    # (poster, rider, item, pickup, dropoff, pstate, dstate, fee, status)
    (u_irole, None, '2 cartons of shoes', 'Yaba', 'Ikeja', 'Lagos', 'Lagos', 2500, 'open'),
    (u_brown, None, 'Laptop charger', 'Lekki', 'Victoria Island', 'Lagos', 'Lagos', 2000, 'open'),
    (u_manual, None, 'Birthday cake', 'Surulere', 'Gbagada', 'Lagos', 'Lagos', 3000, 'open'),
    (u_manual3, None, '5 yards of ankara fabric', 'Ketu', 'Oshodi', 'Lagos', 'Lagos', 1500, 'open'),
    (u_daily, None, 'Grocery bag', 'Agege', 'Alimosho', 'Lagos', 'Lagos', 1000, 'open'),
    (u_manual, u_daily, 'Wedding souvenirs', 'Ikeja', 'Maryland', 'Lagos', 'Lagos', 3500, 'delivered'),
    (u_test, u_manual, 'Office documents', 'Yaba', 'Lekki', 'Lagos', 'Lagos', 4000, 'delivered'),
    (u_irole, u_manual2, 'Phone & accessories', 'Surulere', 'Ikeja', 'Lagos', 'Lagos', 2500, 'delivered'),
    (u_brown, u_manual3, 'Artwork frame', 'Lekki', 'Ikeja', 'Lagos', 'Lagos', 5000, 'delivered'),
    (u_manual2, u_test, 'Food pack', 'Oshodi', 'Agege', 'Lagos', 'Lagos', 1200, 'delivered'),
    (u_irole, u_manual3, 'Generator part', 'Ikeja', 'Ketu', 'Lagos', 'Lagos', 3000, 'delivered'),
    (u_daily, u_brown, 'Phone battery', 'Alimosho', 'Yaba', 'Lagos', 'Lagos', 1800, 'delivered'),
    (u_manual3, u_irole, 'Keke spare part', 'Mushin', 'Mile 12', 'Lagos', 'Lagos', 2200, 'delivered'),
    (u_test, u_irole, 'Textbooks', 'Yaba', 'UNILAG', 'Lagos', 'Lagos', 1500, 'delivered'),
]

DELIVERY_RATINGS = [
    (u_manual, u_daily, 5),
    (u_test, u_manual, 4),
    (u_irole, u_manual2, 5),
    (u_brown, u_manual3, 5),
    (u_manual2, u_test, 3),
    (u_irole, u_manual3, 4),
    (u_daily, u_brown, 5),
    (u_manual3, u_irole, 5),
    (u_test, u_irole, 4),
]

SKILLS = [
    # (user, category, title, area, state, charge, description)
    (u_manual, 'tailor', 'Tailor — kaftan & native outfits', 'Yaba', 'Lagos', 15000, 'Native wears, kaftan, agbada, and simple tailoring. I sew quality with fast turnarounds.'),
    (u_manual2, 'nailtech', 'Nail tech — gel & acrylic', 'Lekki', 'Lagos', 8000, 'Gel, acrylic, pedicure and nail art. Home service available in Lekki.'),
    (u_manual3, 'barbing', 'Barbing — clipper & lineup', 'Ikeja', 'Lagos', 1500, 'Clean clipper cuts, tapers and lineups. Salon at Ikeja.'),
    (u_daily, 'makeup', 'Makeup — bridal & occasion', 'Surulere', 'Lagos', 20000, 'Bridal, traditional and party makeup. On-location available.'),
    (u_irole, 'other', 'Event decorations', 'Ketu', 'Lagos', 25000, 'Birthday and event decor setups within Lagos.'),
    (u_brown, 'tailor', 'Tailor — alterations & repairs', 'Oshodi', 'Lagos', 3000, 'Fast alterations: hemming, taking in, repairs.'),
    (u_test, 'makeup', 'Makeup — soft glam', 'Gbagada', 'Lagos', 12000, 'Soft glam and beauty. I also teach beginners.'),
]

PROFILE_STATES = {
    u_manual: 'Lagos',
    u_manual2: 'Lagos',
    u_manual3: 'Lagos',
    u_daily: 'Lagos',
    u_irole: 'Ogun',
    u_brown: 'Oyo',
    u_test: 'Lagos',
}

PROFILE_AREAS = {
    u_manual: 'Yaba',
    u_manual2: 'Lekki',
    u_manual3: 'Ikeja',
    u_daily: 'Surulere',
    u_irole: 'Abeokuta',
    u_brown: 'Ibadan',
    u_test: 'Gbagada',
}

PROFILE_META = {
    u_manual: ('0803111222', 'both', 6, 'Tailor with 6 years sewing kaftan, agbada and native outfits. Fast and neat.'),
    u_manual2: ('0804111333', 'worker', 3, 'Nail tech doing gel, acrylic and nail art. Home service across Lekki.'),
    u_manual3: ('0805111444', 'worker', 5, 'Barber with clean clipper cuts, tapers and lineups at my Ikeja shop.'),
    u_daily: ('0806111555', 'worker', 7, 'Makeup artist for bridal, traditional and party looks. On-location available.'),
    u_irole: ('0807111666', 'both', 4, 'Event decorator based in Abeokuta. I set up birthdays and small events.'),
    u_brown: ('0808111777', 'client', None, ''),
    u_test: ('0809111888', 'both', 2, 'Soft glam makeup artist and tutor in Gbagada.'),
}

HIRES = [
    # (skill_id_ref, client, item, details, qty, when, where, state, budget, status)
    (0, u_brown, 'Kaftan and trouser set', 'Navy blue, 2XL', 2, '2026-08-15', 'Yaba', 'Lagos', 30000, 'completed'),
    (0, u_manual3, 'Agbada set', 'Kente print', 1, '2026-09-01', 'Ikeja', 'Lagos', '', 'requested'),
    (1, u_irole, 'Full set of acrylic nails', 'Long, coffin shape', 1, '2026-08-12', 'Lekki', 'Lagos', 8000, 'completed'),
    (2, u_test, 'Lineup and fade', '', 1, '2026-08-10', 'Ikeja', 'Lagos', '', 'requested'),
    (3, u_manual, 'Bridal makeup on-location', 'Traditional look, 3 bridesmaids', 4, '2026-12-19', 'Surulere', 'Lagos', 60000, 'completed'),
    (4, u_daily, 'Birthday decor for 30 people', 'Blue and gold theme', 1, '2026-09-20', 'Ketu', 'Lagos', 25000, 'requested'),
    (5, u_manual2, 'Hem three trousers', '', 3, '2026-08-08', 'Oshodi', 'Lagos', '', 'completed'),
]

SKILL_RATINGS = [
    (0, u_brown, u_manual, 5),
    (1, u_irole, u_manual2, 5),
    (3, u_manual, u_daily, 4),
    (5, u_manual2, u_brown, 4),
]

def ensure_user_meta(u, gender_idx):
    if not u.first_name:
        u.first_name = names[u.id % len(names)]
        u.save()

created_deliveries = []
created_skills = []

for i, (poster, rider, item, pickup, dropoff, pstate, dstate, fee, status) in enumerate(DELIVERIES):
    d = Delivery.objects.create(
        poster=poster, rider=rider,
        item_description=item, pickup_area=pickup, dropoff_area=dropoff,
        pickup_state=pstate, dropoff_state=dstate,
        fee=fee, status=status,
        created_at=timezone.now() - timedelta(days=random.randint(0, 14), hours=random.randint(0, 8)),
    )
    d.save()
    DeliveryTracking.objects.create(delivery=d, status=status,
                                    note=f'Seeded status: {status}')
    if status == 'delivered':
        DeliveryTracking.objects.create(delivery=d, status='picked_up',
                                        note=f'Picked up by {rider.username}')
        DeliveryTracking.objects.create(delivery=d, status='delivered',
                                        note=f'Delivered by {rider.username}')
    created_deliveries.append(d)

for (poster, rider, stars) in DELIVERY_RATINGS:
    # map back to the matching created delivery by poster/rider/item guess
    d = next((x for x in created_deliveries
              if x.poster == poster and x.rider == rider and x.status == 'delivered'
              and not hasattr(x, 'rating')), None)
    if d:
        DeliveryRating.objects.create(delivery=d, rater=poster, rider=rider, stars=stars)

for u, st in PROFILE_STATES.items():
    u.profile.state = st
    u.profile.save(update_fields=['state'])
    u.profile.area = PROFILE_AREAS.get(u, '')
    u.profile.save(update_fields=['area'])
    if u in PROFILE_META:
        phone, role, years, bio = PROFILE_META[u]
        u.profile.phone = phone
        u.profile.role = role
        u.profile.years_of_experience = years
        u.profile.bio = bio
        u.profile.save(update_fields=['phone', 'role', 'years_of_experience', 'bio'])

for i, (user, cat, title, area, state, charge, desc) in enumerate(SKILLS):
    s = SkillListing.objects.create(
        user=user, category=cat, title=title, area=area, state=state,
        charge=charge, description=desc, is_active=True,
        created_at=timezone.now() - timedelta(days=random.randint(0, 10)),
    )
    created_skills.append(s)

for (skill_idx, client, item, details, qty, when_str, where, state, budget, status) in HIRES:
    s = created_skills[skill_idx]
    when = None
    if when_str:
        when = datetime.datetime.strptime(when_str, '%Y-%m-%d').date()
    h = HireRequest.objects.create(
        skill=s, client=client,
        item=item, details=details, quantity=qty,
        when_needed=when, where=where, state=state or s.state,
        budget=budget if budget else None,
        status=status,
    )
    if status == 'completed':
        for (sidx, cli, wk, stars) in SKILL_RATINGS:
            if sidx == skill_idx and cli == client and wk == s.user:
                if not hasattr(h, 'rating'):
                    SkillRating.objects.create(hire_request=h, client=client, worker=wk, stars=stars)

print('Done seeding market data.')
print('deliveries:', Delivery.objects.count())
print('skills:', SkillListing.objects.count())
print('hires:', HireRequest.objects.count())
print('delivery ratings:', DeliveryRating.objects.count())
print('skill ratings:', SkillRating.objects.count())
