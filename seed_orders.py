import datetime

from django.contrib.auth.models import User

from delivery.models import HireRequest, SkillListing, SkillRating

u_brown = User.objects.get(username='brownrolls4@gmail.com')
u_irole = User.objects.get(username='iroledev')
u_manual = User.objects.get(username='manualtest')
u_manual2 = User.objects.get(username='manualtest2')
u_manual3 = User.objects.get(username='manualtest3')
u_daily = User.objects.get(username='dailycheck')
u_test = User.objects.get(username='test')

skills = list(SkillListing.objects.order_by('id'))
print('skill count:', len(skills))

HIRES = [
    # (skill_id_ref, client, item, details, qty, when, where, budget, status)
    (0, u_brown, 'Kaftan and trouser set', 'Navy blue, 2XL', 2, '2026-08-15', 'Yaba', 30000, 'completed'),
    (0, u_manual3, 'Agbada set', 'Kente print', 1, '2026-09-01', 'Ikeja', '', 'requested'),
    (1, u_irole, 'Full set of acrylic nails', 'Long, coffin shape', 1, '2026-08-12', 'Lekki', 8000, 'completed'),
    (2, u_test, 'Lineup and fade', '', 1, '2026-08-10', 'Ikeja', '', 'requested'),
    (3, u_manual, 'Bridal makeup on-location', 'Traditional look, 3 bridesmaids', 4, '2026-12-19', 'Surulere', 60000, 'completed'),
    (4, u_daily, 'Birthday decor for 30 people', 'Blue and gold theme', 1, '2026-09-20', 'Ketu', 25000, 'requested'),
    (5, u_manual2, 'Hem three trousers', '', 3, '2026-08-08', 'Oshodi', '', 'completed'),
]

SKILL_RATINGS = [
    (0, u_brown, u_manual, 5),
    (1, u_irole, u_manual2, 5),
    (3, u_manual, u_daily, 4),
    (5, u_manual2, u_brown, 4),
]

orders = []
for (skill_idx, client, item, details, qty, when_str, where, budget, status) in HIRES:
    s = skills[skill_idx]
    when = None
    if when_str:
        when = datetime.datetime.strptime(when_str, '%Y-%m-%d').date()
    h = HireRequest.objects.create(
        skill=s, client=client,
        item=item, details=details, quantity=qty,
        when_needed=when, where=where,
        budget=budget if budget else None,
        status=status,
    )
    orders.append((skill_idx, client, s, h))

for (sidx, cli, wk, stars) in SKILL_RATINGS:
    entry = next((o for o in orders if o[0] == sidx and o[1] == cli and o[2].user == wk), None)
    if entry:
        h = entry[3]
        if h.status == 'completed' and not hasattr(h, 'rating'):
            SkillRating.objects.create(hire_request=h, client=cli, worker=wk, stars=stars)

print('hires:', HireRequest.objects.count())
print('skill ratings:', SkillRating.objects.count())
