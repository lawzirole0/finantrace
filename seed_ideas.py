import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
django.setup()
from ideas.models import Idea

Idea.objects.all().delete()

ideas = [
    {
        'title': 'Mobile Food Cart',
        'description': 'Start cooking from your kitchen and serving neighbors - then scale to a cart, then a truck, then a restaurant.',
        'long_description': '''Everyone starts somewhere. You don't need a shop to begin selling food. If you can cook a dish that people love, you already have a business. Start by cooking from your kitchen and selling to neighbors, coworkers, or at church/mosque gatherings. Take orders on WhatsApp. Deliver by hand or bike.

Step 1 - Your Comfort Zone: Cook your best dish. Package it. Sell to 5 people you know. Charge whatever feels fair. Get their feedback. Improve. Repeat.

Step 2 - Grow: Once you have 10 regular customers, invest in a simple cart ($200-500). Position it near a busy junction, market, or office area. You're now a real food vendor.

Step 3 - Creative Expansion: Add a second menu item. Offer weekly meal plans for office workers. Partner with a delivery rider. Create a "Special Friday" to build excitement. Start an Instagram page showing your food. Eventually, hire someone to run the cart while you plan a second one.

The beauty of food is that people eat every day. If your food is good and consistent, your customers will become your marketers. A food cart in a good location can earn $200-500/month in profit - enough to support a family in most countries.''',
        'industry': 'food',
        'market_demand': 92,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 8000,
        'profit_range_max': 36000,
        'monthly_revenue_min': 1500,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 500,
        'startup_cost_max': 3000,
        'time_to_revenue': 1,
        'time_to_profit': 2,
        'growth_potential': 65,
        'why_now': 'Urbanization is increasing everywhere. People eat out more than ever. Food carts have the lowest overhead of any food business. You can start today with what you have.',
        'steps_to_start': 'Cook your best dish and sell to 5 people you know\nGet feedback and adjust your recipe\nBuy basic packaging (foil, containers)\nSet up a WhatsApp order group\nMove to a cart once you have 10+ regulars\nOpen early and stay consistent every day',
        'key_metrics': 'How many customers you serve daily\nHow much they spend on average\nHow many come back (return rate)\nYour food cost vs selling price',
        'strategies': '''Start from your kitchen - no shop needed
Specialize in ONE dish people love
Use WhatsApp for orders and updates
Post food photos daily on social media
Offer a "bring a friend" discount
Track every naira/dollar you spend and earn''',
        'getting_started_guide': '''Week 1: Cook your single best dish. Package 10 portions in foil or containers. Give 5 away free to friends, neighbors, and coworkers for feedback. Take their honest reviews and photos.

Week 2: Adjust your recipe based on feedback. Set your price (aim for 3x your ingredient cost). Start a WhatsApp broadcast list. Post one food photo daily. Take your first 5 paid orders.

Week 3: Identify 2-3 high-traffic spots near you (bus stops, office areas, markets). Ask 3 local shop owners if you can set up a small table outside their shop during lunch hours. Offer them a free meal as incentive.

Week 4: Buy basic packaging supplies in bulk (50 foil containers, 50 napkins, cooler bag). Create a simple daily menu on your WhatsApp status. Approach one office or school to offer weekly lunch delivery. Target 10+ sales per day by end of month.''',
        'market_guide': '''Who buys: Office workers, students, market traders, busy parents, factory workers.

What they pay: $1-3 per meal (lunch), $2-5 per packed dinner. Average ticket $2-4.

Where to find them: Outside offices at lunchtime (12-2pm), near bus stops and motor parks, inside markets, school gates, WhatsApp groups for estates/neighborhoods, Facebook community groups.

Revenue streams: Daily meal sales (primary), weekly meal plans for offices ($10-20/week per person), event catering (party food trays), cooking classes, selling your signature sauce or spice mix.

Pricing tip: Start slightly below competitors to attract customers, then raise prices once you have loyal regulars. Bundle deals work well: "Buy 5 lunches, get 1 free."''',
        'marketing_guide': '''Getting first 10 customers: Give away 5 free meals to friends with a condition - they must post a photo and tag you on WhatsApp status. Offer "first meal half price" to anyone who refers a friend.

Keeping them: Deliver consistently at the same time every day. Remember regular customers' orders. Add a surprise bonus (extra sauce, free drink) once a week. Send a "Friday special" menu every Thursday.

Low-cost tactics: Post mouth-watering food photos daily on WhatsApp status and Instagram. Join neighborhood WhatsApp groups and introduce yourself. Offer free delivery within a small radius. Create a "Bring 3 Friends" promotion where the referrer eats free. Partner with one nearby shop to display your menu. Use handwritten flyers at bus stops and notice boards.''',
        'growth_guide': '''Scaling steps:
1. Hire one assistant to help cook and deliver ($200-400/month)
2. Add a second signature dish to your menu
3. Get a proper food cart or table setup ($200-500)
4. Secure a permanent spot near a busy area
5. Offer weekly meal subscription plans
6. Hire a delivery person on commission
7. Add catering for small events (office parties, birthdays)

Mindset: Start small and perfect ONE dish before adding more. Consistency beats variety. Track every expense and every sale daily. Your reputation is everything - one bad meal can lose 10 customers. Be patient - most food businesses take 3-6 months to become consistently profitable. The goal is not perfection but reliability.''',
        'resources_guide': '''Equipment: Cooking pots and pans ($50-100), cooler bag/box ($15-30), foil containers bulk pack ($10-20 for 100), portable gas cooker ($30-60), cutting board and knives ($10-20), serving spoon and tongs ($5-10), apron ($5-10). Total startup: $130-250.

Supplies: Buy ingredients from wholesale markets for best prices. Rice, beans, spaghetti, vegetable oil, onions, tomatoes, peppers - buy weekly. Get packaging from wholesale packaging stores or order online. Seasonings and spices buy in bulk monthly.

Where to buy: Local wholesale food markets (cheapest), online bulk suppliers (Alibaba for packaging), local supermarkets for specialty items.

Permits/licenses: Food handler's health certificate ($10-50), local market stall permit ($20-100/year), business registration ($20-50). Check your local council requirements - some areas are lenient for home-based food sellers.

Training: YouTube channels like "Workshop" and "Cooking with Dog," free online food safety courses on Coursera or Udemy, local community college cooking classes ($50-200).''',
        'icon': 'lunch_dining',
    },
    {
        'title': 'Laundry & Dry Cleaning',
        'description': 'Wash clothes for your neighbors first - then buy machines and build a proper laundry business.',
        'long_description': '''You don't need a shop and machines to start a laundry business. Many successful laundry owners started by washing clothes for neighbors and friends. A bucket, soap, and a drying line can get you your first customers.

Step 1 - Your Comfort Zone: Offer to wash clothes for 3-5 neighbors. Charge per bag or per kg. Do a great job - iron neatly, fold properly, deliver on time. Word will spread fast.

Step 2 - Grow: Once you have 15-20 regular customers, rent a small space and buy 2-3 washing machines. Hire one helper. Set up a pickup and delivery schedule.

Step 3 - Creative Expansion: Offer subscription packages ("Pay weekly, we wash everything"). Add ironing as a premium service. Partner with apartment buildings and hostels. Create a simple loyalty card - every 10th wash is free. Use WhatsApp for order booking and delivery tracking.

Laundry is a recession-proof business. People always need clean clothes. The key is reliability - same quality, same time, every week.''',
        'industry': 'services',
        'market_demand': 88,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 12000,
        'profit_range_max': 48000,
        'monthly_revenue_min': 2000,
        'monthly_revenue_max': 6000,
        'startup_cost_min': 3000,
        'startup_cost_max': 15000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 70,
        'why_now': 'Dual-income households are rising globally. People prefer outsourcing laundry. Delivery apps make pickup/delivery easier than ever.',
        'steps_to_start': 'Offer to wash for 3-5 neighbors first\nCharge per bag or per kg\nDeliver perfectly washed and ironed clothes\nOnce you have 15+ customers, buy machines\nHire one helper to scale\nSet up WhatsApp for orders',
        'key_metrics': 'Number of kg washed per week\nHow many customers come back\nHow much you earn per wash\nHow fast you turnaround orders',
        'strategies': '''Start with a bucket and soap - no machines needed
Always deliver on time (trust is everything)
Offer weekly subscription packages
Partner with apartment complexes
Create a loyalty card system
Use WhatsApp for booking and delivery updates''',
        'getting_started_guide': '''Week 1: Offer to wash clothes for 3-5 neighbors for free or at a very low price. Use your own bucket, soap, and drying line. Focus on delivering perfectly clean, neatly folded clothes. Get their honest feedback.

Week 2: Set your pricing (per bag or per kg). Create a WhatsApp broadcast list of your first customers. Start a pickup and delivery schedule - collect Monday, deliver Wednesday. Post photos of neatly folded laundry on your WhatsApp status.

Week 3: Expand to 10 customers. Ask each satisfied customer to refer one friend. Create a simple price list on paper or phone. Approach apartment buildings and hostels nearby. Offer "first wash half price" to new customers.

Week 4: Upgrade to better soap and starch for premium finish. Buy additional drying racks if needed. Create a simple loyalty system - every 10th wash gets a discount. Set a fixed weekly schedule your customers can rely on.''',
        'market_guide': '''Who buys: Working professionals, families with children, students in hostels, bachelors, elderly people, dual-income households.

What they pay: $2-5 per kg for washing, $3-8 per kg for washing and ironing, $1-2 for simple ironing only. Average weekly spend per customer: $5-15.

Where to find them: Apartment complexes (knock on doors), near office buildings, university hostels, church/mosque communities, WhatsApp estate groups, Facebook neighborhood groups.

Revenue streams: Per-kg washing (primary), ironing services ($1-3 per garment), subscription weekly packages ($10-25/week), dry cleaning for suits and delicate items, pickup and delivery surcharge, starch and fabric softening add-on.

Pricing tip: Offer "wash only" at the lowest tier, "wash and fold" in the middle, and "wash, iron, and fold" as premium. Subscription packages lock in recurring revenue.''',
        'marketing_guide': '''Getting first 10 customers: Wash clothes free for 5 neighbors and ask them to recommend you to 2 friends each. Put a simple handwritten sign outside your house: "Professional Laundry - Pickup & Delivery." Join your neighborhood WhatsApp group and introduce your service.

Keeping them: Deliver on time, every time. Package clothes neatly with tissue paper or bag them properly. Include a small air freshener or sachet with each delivery. Send a WhatsApp reminder before pickup day.

Low-cost tactics: Door-to-door flyers in apartment buildings. Offer a "Refer a friend, get 1 wash free" program. Post before/after photos (dirty vs clean clothes) on WhatsApp status. Partner with estate security guards who know everyone. Offer free pickup within a 1km radius. Create an Instagram page showing your neat folding and packaging.''',
        'growth_guide': '''Scaling steps:
1. Buy 2 washing machines (used is fine, $200-500 each)
2. Rent a small space near a residential area ($100-300/month)
3. Hire one helper for pickup/delivery
4. Add ironing as a separate premium service
5. Offer subscription weekly packages
6. Partner with hostels and apartment buildings for bulk contracts
7. Add dry cleaning services (higher margins)

Mindset: Reliability is everything in laundry. People trust you with their personal clothes - never break that trust. Start with hand washing if you cannot afford machines - the skill matters more than equipment. Track every customer's preferences. Build systems: pickup days, delivery days, ironing schedules. The business rewards consistency over creativity. Most laundry businesses become profitable within 3-4 months.''',
        'resources_guide': '''Equipment: 2 buckets ($5-10), laundry soap and detergent ($10-20/month), drying line/rack ($10-30), iron and ironing board ($30-50), hangers ($5-10), laundry bags for transport ($5-10). For scaling: used washing machine ($200-500), spin dryer ($50-100). Total startup: $65-230 for basic, $350-850 with machines.

Supplies: Buy detergent, soap, and starch from wholesale markets monthly. Fabric softener and bleach in bulk. Plastic hangers and garment bags from wholesale stores. Tissue paper and ribbon for premium packaging.

Where to buy: Wholesale detergent suppliers, local appliance stores for used machines, online marketplaces for ironing boards and racks, packaging supply stores for garment bags.

Permits/licenses: Business registration ($20-50), local trading license ($30-100/year), health and safety clearance may be needed in some areas for commercial laundry. Check local requirements.

Training: YouTube channels on laundry techniques and stain removal, free online business courses on Shopify and Google, local community college short courses on textile care ($20-100).''',
        'icon': 'local_laundry_service',
    },
    {
        'title': 'Phone Accessories & Repair',
        'description': 'Start by selling phone cases and chargers at a small table - then add repair services and grow into a full tech shop.',
        'long_description': '''There are over 6 billion phone users worldwide. Every one of them needs a case, a charger, or eventually a screen repair. The markup on accessories is huge - a case that costs $1 sells for $5-15.

Step 1 - Your Comfort Zone: Buy 20-30 popular phone accessories (cases, chargers, earphones) from a wholesale market. Set up a small table near a bus stop, market, or school gate. Sell after work or on weekends.

Step 2 - Grow: Once you're selling 10+ items daily, move to a small kiosk. Learn basic phone repair from YouTube (screen replacement, battery swap). Add repair services alongside your accessories.

Step 3 - Creative Expansion: Stock accessories for the latest phone models first. Offer "fix now, pay later" for trusted customers. Create combo deals (case + screen protector). Partner with a phone dealer for referrals. Eventually, offer phone insurance or warranty on repairs.

This business works in every city, every country. Phones break, cases get old, chargers stop working - you'll always have customers.''',
        'industry': 'retail',
        'market_demand': 95,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 10000,
        'profit_range_max': 40000,
        'monthly_revenue_min': 1500,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 500,
        'startup_cost_max': 5000,
        'time_to_revenue': 0,
        'time_to_profit': 1,
        'growth_potential': 72,
        'why_now': 'Smartphone adoption is still growing in developing countries. Every new phone model creates demand for new accessories. Repair skills are easily learned from YouTube.',
        'steps_to_start': 'Buy 20-30 popular accessories from wholesale\nSet up a small table near a busy spot\nSell after work or on weekends\nLearn basic repairs from YouTube\nMove to a kiosk once selling 10+ daily\nAlways stock the newest phone models',
        'key_metrics': 'How many items you sell daily\nYour profit margin per item\nHow fast you sell new stock\nHow many repair customers you get',
        'strategies': '''Start with a small table - no shop needed
Always stock the latest phone models
Offer same-day screen repair
Bundle case + screen protector deals
Display repair price list clearly
Build trust with transparent pricing''',
        'getting_started_guide': '''Week 1: Research which phone models are most popular in your area (visit phone shops, ask friends). Visit a wholesale market and buy 20-30 accessories for those models: cases, chargers, earphones, screen protectors. Budget $50-150.

Week 2: Set up a small table or mat near a bus stop, school gate, or market entrance. Display your items neatly. Price everything with visible tags. Sell after work hours or on weekends. Track what sells and what doesn't.

Week 3: Reorder your best-selling items. Add phone holders, power banks, and cables. Start watching YouTube tutorials on basic phone repair (screen replacement, battery swap, charging port fix). Practice on old broken phones.

Week 4: Add a small repair sign next to your accessories. Offer simple repairs (screen protector installation, battery replacement). Create a WhatsApp group for your customers to announce new stock. Approach 2-3 phone shop owners about supplying accessories wholesale.''',
        'market_guide': '''Who buys: Students, office workers, market traders, anyone with a smartphone (which is almost everyone).

What they pay: Cases $2-8, chargers $3-10, earphones $2-8, screen protectors $1-5, screen repair $15-50, battery replacement $10-25, charging port fix $10-30.

Where to find them: Near phone shops (customers coming out), school and university gates, bus stops and motor parks, market areas, office complexes during lunch, WhatsApp buy-and-sell groups.

Revenue streams: Accessories sales (high volume, 2-3x markup), phone repair services (high margin), bulk supply to small shops, phone insurance referral commissions, screen protector installation service.

Pricing tip: Accessories have 200-400% markup. Repair services have even higher margins. Bundle accessories: "Buy case + screen protector for $6 instead of $8 separately." Always have something at $1-2 for impulse buys.''',
        'marketing_guide': '''Getting first 10 customers: Set up at a busy spot during peak hours. Offer "buy 2 accessories, get 10% off." Install free screen protectors to attract foot traffic. Give your number to everyone and ask them to save it.

Keeping them: Text customers when new stock arrives for their phone model. Offer a 1-week guarantee on all accessories. Give loyalty discounts: "Buy 5 items, get the 6th at half price." Keep your WhatsApp status updated with new products.

Low-cost tactics: Post product photos on WhatsApp status and Instagram daily. Join phone buy-and-sell groups on Facebook. Offer "free screen protector installation with any purchase." Set up near a phone shop (not competing, complementary). Hand out small flyers with your phone number. Ask satisfied customers to recommend you to 2 friends.''',
        'growth_guide': '''Scaling steps:
1. Move from a table to a small kiosk or stall ($100-300/month rent)
2. Master 3-4 repair skills (screen, battery, charging port, speaker)
3. Stock accessories for 10+ phone models
4. Hire one helper to manage sales while you do repairs
5. Get a small shop with both retail and repair sections
6. Add phone buying and selling (trade-in)
7. Offer express repair service (1-hour turnaround) at premium pricing

Mindset: The phone accessories market moves fast - new phone models come out regularly, so stock the latest models first. Build relationships with wholesale suppliers for better prices. Learn one new repair skill every month. Trust and speed are your competitive advantages. People will wait for you if you are fast and reliable. Most phone accessory sellers become profitable within the first month.''',
        'resources_guide': '''Equipment: Display table or rack ($20-50), phone stand holders ($10-20), price tags and labels ($5), basic repair toolkit ($30-80: screwdrivers, pry tools, suction cup, tweezers), magnifying glass or stand ($10-20), anti-static wrist strap ($5). Total startup: $80-200.

Supplies: Phone cases, chargers, earphones, screen protectors, cables, power banks, phone holders, cleaning kits. Buy from wholesale markets or online platforms like Alibaba, 1688, or Jumia/Konga depending on your region.

Where to buy: Electronics wholesale markets (best prices), Alibaba.com or 1688.com for bulk orders, local distributors for fast restocking, Amazon for specialty repair tools.

Permits/licenses: Market stall permit ($20-100/year), business registration ($20-50), phone repair certification (optional but builds trust, $50-200 for online courses).

Training: YouTube channels like Phone Repair Guru, iFixit repair guides (free), online courses on Udemy for phone repair ($10-30), practice on old broken phones before working on customer devices.''',
        'icon': 'smartphone',
    },
    {
        'title': 'Home Cleaning Service',
        'description': 'Start cleaning for friends and family - then build a team and serve entire neighborhoods.',
        'long_description': '''Cleaning is one of the easiest businesses to start because the skill is something you already have. You know how to clean your own home. Now do it for someone else and get paid.

Step 1 - Your Comfort Zone: Offer to clean for 2-3 friends or family members. Charge a flat rate per room or per house. Do an amazing job. Ask them to tell their friends.

Step 2 - Grow: Once you have 8-10 regular clients, hire one helper. Create a simple checklist for every job. Offer weekly and biweekly packages. Print basic business cards.

Step 3 - Creative Expansion: Add deep cleaning as a premium service. Target apartment complexes (clean multiple units in one trip). Offer move-in/move-out cleaning for new tenants. Create a "Spring Cleaning" seasonal promotion. Partner with real estate agents who need cleaning for new homeowners.

The best marketing is doing excellent work. Every clean house is an advertisement. Happy customers will refer you without being asked.''',
        'industry': 'services',
        'market_demand': 85,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 10000,
        'profit_range_max': 40000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 4000,
        'startup_cost_min': 200,
        'startup_cost_max': 1000,
        'time_to_revenue': 0,
        'time_to_profit': 1,
        'growth_potential': 75,
        'why_now': 'Urban lifestyles mean less time for cleaning. Post-pandemic hygiene awareness increased demand. Low barrier to entry everywhere.',
        'steps_to_start': 'Clean for 2-3 friends first (free or cheap)\nGet feedback and improve\nBuy basic cleaning supplies ($100)\nSet clear pricing per room/house\nAsk every client for one referral\nHire your first helper after 10 clients',
        'key_metrics': 'Number of active clients\nHow much you earn per cleaning\nHow many clients come back\nHow many referrals each client brings',
        'strategies': '''Start with people you know - no marketing needed
Always bring your own supplies
Use a checklist for every job
Offer deep cleaning as a premium add-on
Target apartment complexes
Get testimonials from happy clients''',
        'getting_started_guide': '''Week 1: Clean your own home thoroughly and take before/after photos. Offer to clean for 2-3 friends or family members for free. Focus on doing an exceptional job - they are your first portfolio and references.

Week 2: Create a simple cleaning checklist (kitchen, bathroom, bedrooms, living areas). Set your pricing: $20-40 for a standard apartment, $40-80 for a house. Ask your first clients for written testimonials or video reviews.

Week 3: Print simple business cards ($10 for 100). Approach neighbors and people in your WhatsApp groups. Offer a "first clean 30% off" promotion. Visit apartment complexes and ask building managers if you can put up a flyer.

Week 4: Book your first 5 paying clients. Buy proper cleaning supplies in bulk ($100-150). Create a weekly schedule. Set up a WhatsApp group for your clients to send reminders and updates. Ask every satisfied client to refer one friend.''',
        'market_guide': '''Who buys: Working professionals, dual-income families, elderly people, new mothers, people with large houses, landlords between tenants, real estate agents staging properties.

What they pay: $20-40 for a basic apartment clean, $40-80 for a house, $80-150 for deep cleaning, $30-60 for move-in/move-out clean, $15-25 for regular weekly maintenance clean.

Where to find them: Apartment complexes (knock on doors), WhatsApp estate/neighborhood groups, Facebook community groups, real estate agents (they need cleaners for new tenants), offices for commercial cleaning, Airbnb hosts for turnover cleaning.

Revenue streams: Regular weekly/biweekly cleaning (primary, recurring revenue), deep cleaning (premium, 2-3x regular price), move-in/move-out cleaning, window cleaning, carpet cleaning, post-construction cleanup, Airbnb turnover cleaning.

Pricing tip: Offer package deals: "Weekly clean = $15/session (save $5)" to lock in recurring revenue. Charge extra for deep cleaning tasks like oven cleaning, fridge cleaning, and window washing.''',
        'marketing_guide': '''Getting first 10 customers: Clean for 5 people you know for free or cheap in exchange for testimonials and referrals. Put a small ad in your neighborhood WhatsApp group with before/after photos. Ask building security guards to recommend you.

Keeping them: Always bring your own supplies (professional impression). Use a checklist and leave it completed on the kitchen table. Send a "thank you" message after every clean. Offer a small discount for monthly bookings.

Low-cost tactics: Post before/after transformation photos on WhatsApp status and Instagram. Leave 2-3 business cards at each client's home for their friends. Partner with real estate agents who need cleaning for new homeowners. Offer "spring cleaning" seasonal promotions. Create a Google Business Profile (free). Ask apartment managers to include your flyer in welcome packs for new tenants.''',
        'growth_guide': '''Scaling steps:
1. Hire your first helper after 10 regular clients
2. Create a standard cleaning checklist for quality control
3. Add deep cleaning as a premium service ($80-150 per job)
4. Target apartment complexes (clean multiple units in one visit)
5. Offer move-in/move-out cleaning for real estate agents
6. Add commercial office cleaning for bigger contracts
7. Hire 3-5 cleaners and become a manager, not a cleaner

Mindset: The cleaning business scales through people, not just your own labor. Your first hire changes everything - suddenly you can take 2-3 jobs simultaneously. Quality control becomes your new job. Always over-deliver on the first clean to win loyalty. Be professional: uniform, on time, thorough. Most cleaning businesses are profitable from month 1 because overhead is so low. The key is consistency - same great quality every time.''',
        'resources_guide': '''Equipment: Bucket ($5), mop and wringer ($10-15), spray bottles ($3-5), microfiber cloths ($10-15), vacuum cleaner (basic, $50-100 for scaling), squeegee for windows ($10), rubber gloves ($3), cleaning apron ($5). Total startup: $50-160.

Supplies: All-purpose cleaner, bleach, glass cleaner, bathroom cleaner, floor polish, dish soap, trash bags, paper towels, scrub brushes, duster. Buy in bulk from wholesale stores. Budget: $30-50/month.

Where to buy: Wholesale cleaning supply stores (best prices), Amazon or online suppliers for professional-grade products, local supermarkets for basics, dollar stores for microfiber cloths and spray bottles.

Permits/licenses: Business registration ($20-50), local trading license ($30-100/year), cleaning business insurance ($100-300/year recommended but not required everywhere), liability insurance for protecting against property damage claims.

Training: YouTube cleaning channels like "Clean My Space" and "How to Clean That," free online courses on business management, local community college short courses on professional cleaning techniques ($20-50).''',
        'icon': 'cleaning_services',
    },
    {
        'title': 'Tailoring & Fashion Design',
        'description': 'Start with alterations and simple sewing - then design your own clothes and build a fashion brand.',
        'long_description': '''Tailoring is a skill that feeds families for generations. You don't need to design haute couture to start. Begin with simple alterations - hemming trousers, fixing zips, taking in waistbands. These are quick, easy, and people always need them.

Step 1 - Your Comfort Zone: Practice basic alterations on old clothes. Offer free alterations to friends to build confidence and a portfolio. Then start charging for your work.

Step 2 - Grow: Set up near a market or residential area. Offer school uniforms and work uniforms - consistent, repeat orders. Add simple custom clothing (skirts, shirts, traditional wear).

Step 3 - Creative Expansion: Create your own designs and sell on Instagram. Offer made-to-measure wedding and event wear. Partner with fabric shops for referrals. Start a YouTube channel showing your sewing process. Eventually, hire apprentices and train them in your style.

Fashion never dies. People always need clothes that fit well. Your unique style is your competitive advantage.''',
        'industry': 'fashion',
        'market_demand': 87,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 8000,
        'profit_range_max': 35000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 4000,
        'startup_cost_min': 300,
        'startup_cost_max': 2000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 70,
        'why_now': 'Fast fashion dissatisfaction is growing. People want unique, well-fitting clothes. Custom tailoring offers what mass production cannot.',
        'steps_to_start': 'Practice basic alterations on old clothes\nOffer free work to 5 friends\nStart charging once confident\nSet up near a market or residential area\nOffer school and work uniforms\nBuild portfolio with photos of your work',
        'key_metrics': 'Number of garments completed per week\nHow much you earn per garment\nHow many clients come back\nYour most popular services',
        'strategies': '''Start with alterations - quick, easy, profitable
Specialize in one niche (weddings, uniforms, everyday wear)
Always deliver on time
Use fabric samples as a catalog
Offer payment plans for expensive orders
Partner with fabric shops for referrals''',
        'getting_started_guide': '''Week 1: Gather 3-5 old clothes and practice basic alterations - hemming trousers, taking in a waist, fixing a zip. Watch YouTube tutorials for each technique. Take before/after photos of your work.

Week 2: Offer free alterations to 5 friends or neighbors. Focus on precision - every stitch must be neat. Get honest feedback on fit and finish. Build confidence and a small portfolio of your work.

Week 3: Set your pricing: $2-5 for hems, $3-8 for zip replacements, $5-15 for taking in garments. Put up a small sign near a market or residential area. Join WhatsApp sewing groups in your area.

Week 4: Start charging for your work. Approach school administrators about school uniform alterations. Approach local churches/mosques about traditional wear. Post your best work on WhatsApp status. Set up a regular working schedule and location.''',
        'market_guide': '''Who buys: Parents needing school uniforms, office workers needing alterations, brides and grooms for wedding outfits, church members for traditional wear, fashion-conscious individuals wanting custom clothes.

What they pay: $2-5 for simple hems, $5-15 for zip fixes, $10-30 for uniform sets, $20-50 for simple custom garments, $50-200 for wedding/event wear, $15-40 for traditional outfits.

Where to find them: Schools (uniform work), churches and mosques (traditional wear), wedding planners and event coordinators, fabric shops (they can refer customers), market areas, WhatsApp sewing and fashion groups, Instagram.

Revenue streams: Alterations (fast, recurring), custom garments (higher margin), uniform production (bulk orders), wedding and event wear (premium), fashion design and consultation, teaching sewing skills, selling ready-made accessories.

Pricing tip: Alterations are quick money - a hem takes 10 minutes and earns $3-5. Custom garments are where the real profit is. Always charge 50% upfront for custom orders to cover fabric costs.''',
        'marketing_guide': '''Getting first 10 customers: Offer free alterations to 5 friends and ask each to bring one friend. Set up near a fabric shop where people already buy material. Join school parent WhatsApp groups and offer uniform services.

Keeping them: Always deliver on time - late delivery loses trust forever. Keep customer measurements on file so they don't need to come back for re-measuring. Offer a "return customer" discount. Send WhatsApp reminders before uniform season.

Low-cost tactics: Post photos of your best work on WhatsApp status and Instagram. Create a portfolio book with fabric samples. Partner with fabric shops for mutual referrals. Offer "bring your own fabric" options for budget customers. Hand out business cards at churches and schools. Ask every satisfied customer to refer one person.''',
        'growth_guide': '''Scaling steps:
1. Get a proper sewing machine if you don't have one ($100-300)
2. Specialize in one niche (weddings, uniforms, or everyday wear)
3. Set up near a market or shop with a visible sign
4. Hire one apprentice to help with simple alterations
5. Add custom design services for events
6. Create your own fashion line and sell on Instagram
7. Open a proper shop with fitting area and fabric display

Mindset: Tailoring is a skill that improves with practice - never stop learning new techniques. Specializing in one area (like wedding wear or school uniforms) makes you the expert and commands premium prices. Always deliver on time - this is the #1 rule. Keep fabric samples and photos organized for easy client consultations. The business grows through word of mouth - your work speaks for itself. Profitability depends on volume of alterations and the margin on custom garments.''',
        'resources_guide': '''Equipment: Sewing machine (manual $50-100, electric $100-300), scissors and thread snips ($10-15), measuring tape ($2-3), pins and pincushion ($3-5), iron and ironing board ($30-50), sewing kit with needles and threads ($10-15), dress form/mannequin (optional, $30-80). Total startup: $135-265.

Supplies: Thread in various colors ($20-40), zippers in various sizes ($10-20), buttons ($5-10), interfacing and lining fabric ($10-20), chalk for marking ($2-5), pattern paper ($5-10). Monthly restocking: $20-40.

Where to buy: Fabric wholesale markets (best prices for bulk), online fabric stores for specialty materials, sewing machine dealers (new and used), craft stores for accessories and tools.

Permits/licenses: Business registration ($20-50), local trading license ($30-100/year), no special permits needed for tailoring in most areas. If you open a shop, you'll need a shop license.

Training: YouTube sewing channels (free and comprehensive), online courses on Udemy and Skillshare ($10-30), local tailoring apprenticeships (some are free, some charge $100-500), pattern-making courses online ($20-50).''',
        'icon': 'checkroom',
    },
    {
        'title': 'Baking & Confectionery',
        'description': 'Start baking from your kitchen for friends - then take orders for events and open a bakery.',
        'long_description': '''Baking is one of the most profitable food businesses because the ingredients are cheap but people pay premium prices for celebration cakes and fresh bread. You can start with an oven and basic ingredients.

Step 1 - Your Comfort Zone: Bake your best cake or bread. Share with friends and family. Get feedback. Perfect your recipe. Then start taking small orders - birthday cakes, snack packs for office meetings.

Step 2 - Grow: Set up a regular baking schedule - bread on weekdays, cakes on weekends. Sell through WhatsApp and social media. Offer delivery. Partner with a nearby shop to display your products.

Step 3 - Creative Expansion: Create themed cake designs for children's parties. Offer "monthly bread subscription" for households. Start making pastries, chin-chin, meat pies for variety. Partner with event planners for wedding cake orders. Document your baking on social media - people love watching the process.

Every celebration needs a cake. Every breakfast needs bread. The demand never stops.''',
        'industry': 'food',
        'market_demand': 90,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 10000,
        'profit_range_max': 45000,
        'monthly_revenue_min': 12000,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 500,
        'startup_cost_max': 3000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 78,
        'why_now': 'Home-based food businesses are booming on social media. Custom cakes for events are a growing trend. Bread demand is constant everywhere.',
        'steps_to_start': 'Bake your best recipe and share with friends\nGet feedback and improve\nBuy ingredients in bulk to save money\nStart taking orders on WhatsApp\nPost your work on social media\nOffer delivery for birthday and event cakes',
        'key_metrics': 'How many orders you get per week\nHow much each order earns you\nIngredient cost vs selling price\nHow many customers reorder',
        'strategies': '''Start from your kitchen - no bakery needed
Master 3-5 recipes before expanding
Post your baking process on social media
Offer tasting samples at events
Create a simple menu with clear prices
Take custom cake orders with 48hr notice''',
        'getting_started_guide': '''Week 1: Bake your best cake or bread recipe. Share with 5 friends and family for feedback. Take beautiful photos. Adjust your recipe based on their comments. Cost out every ingredient.

Week 2: Bake a second batch. This time package it nicely and sell to 5 coworkers or neighbors. Start a WhatsApp broadcast list for baking orders. Post your first food photos on Instagram.

Week 3: Set up a regular baking schedule: bread on weekdays, cakes on weekends. Create a simple menu with prices. Approach 2-3 nearby shops about stocking your bread or snacks. Offer free samples to attract your first regulars.

Week 4: Buy ingredients in bulk from a wholesale market (flour, sugar, butter, eggs, baking powder). Get proper packaging with a simple logo or sticker. Set up delivery through a bike rider on commission. Start taking pre-orders for birthday cakes.''',
        'market_guide': '''Who buys: Families for daily bread, office workers for snack packs, parents for birthday cakes, event planners for wedding cakes, churches for fellowship bread, neighbors for chin-chin and meat pies.

What they pay: Bread $0.50-2 per loaf, snack pack $1-3, birthday cake $15-50, wedding cake $50-200, chin-chin and meat pies $1-3 per pack, meat pies $1-2 each.

Where to find them: Office complexes (lunch snack packs), schools (after-school snacks), churches and mosques (fellowship food), event coordinators, neighborhood WhatsApp groups, Instagram and Facebook food groups, local shops for wholesale.

Revenue streams: Daily bread sales (consistent, recurring), custom cakes (high margin, seasonal), snack packs (office lunchboxes), event catering (weddings, parties), baking classes, selling baking recipes or tutorials online.

Pricing tip: Birthday cakes have the highest margins - a $15 cake costs $3-5 in ingredients. Offer tiered pricing: basic cake $15, decorated $25, themed $40. Take 50% deposit for all custom orders.''',
        'marketing_guide': '''Getting first 10 customers: Give away 5 free bread or cake samples to neighbors. Ask each to tell 2 friends. Post a "Grand Opening" offer on WhatsApp: "First order 20% off." Deliver to one office with free samples and a price list.

Keeping them: Always deliver on time for birthday cakes - this is non-negotiable. Include a small freebie with every order (extra muffin, small cookie pack). Send "this week's menu" every Monday on WhatsApp. Remember your regulars' preferences.

Low-cost tactics: Post baking process videos on Instagram Reels and TikTok - people love watching cakes being decorated. Offer "tasting samples" at local events. Partner with coffee shops to sell your pastries. Create a "Bake of the Week" WhatsApp status. Ask satisfied customers to post photos and tag you. Offer "refer a friend, get $2 off your next order."''',
        'growth_guide': '''Scaling steps:
1. Get a proper oven if you only have a small one ($100-300 for used)
2. Add 2-3 new products (pastries, chin-chin, meat pies, doughnuts)
3. Partner with 3-5 shops to stock your bread and snacks daily
4. Hire one helper for packaging and delivery
5. Offer monthly bread subscription for families ($20-30/month)
6. Add event catering for weddings and parties
7. Open a small bakery shop or kiosk

Mindset: Baking is part science, part art. Consistency is critical - your bread must taste the same every time. Master 3-5 recipes before expanding. Track ingredient costs carefully because margins can be thin on bread but excellent on cakes. Social media is your best marketing tool - beautiful cake photos get shared. Take 50% deposit for all custom orders to manage cash flow. Most home bakers become profitable within 2-3 months.''',
        'resources_guide': '''Equipment: Oven (electric $100-300, gas $80-200), mixing bowls ($10-20), baking pans and cake tins ($20-40), measuring cups and spoons ($5-10), whisk and spatula set ($5-10), cooling rack ($5-10), cake turntable ($10-20), piping bags and tips ($10-15). Total startup: $165-355.

Supplies: Flour, sugar, butter, eggs, baking powder, vanilla, cocoa powder, milk, yeast. Buy from wholesale markets. Packaging: cake boxes ($0.50-1 each), bread bags ($0.10-0.20 each), stickers/labels ($10-20 for 200). Monthly ingredients: $50-100.

Where to buy: Wholesale baking ingredient suppliers (flour and sugar in bulk), local markets for eggs and butter, packaging supply stores, online for specialty items like cake decorating supplies.

Permits/licenses: Food handler's health certificate ($10-50), business registration ($20-50), home kitchen may need inspection in some areas. Check local food safety regulations for home-based bakeries.

Training: YouTube baking channels (free and extensive), online courses on Udemy and Skillshare ($10-30), local bakery apprenticeships, free food safety courses on Coursera. Practice is the best teacher - bake regularly.''',
        'icon': 'bakery_dining',
    },
    {
        'title': 'Tutoring & Supplemental Education',
        'description': 'Start teaching subjects you know well - then build a tutoring center and help students pass exams.',
        'long_description': '''If you passed your exams, you can teach someone else. Tutoring is the ultimate zero-capital business - your knowledge IS the product. Start with students you know, teach from your home or theirs.

Step 1 - Your Comfort Zone: Offer to tutor 2-3 students in subjects you're good at. Teach from your home or theirs. Charge a modest fee. Focus on helping them improve - results will bring more students.

Step 2 - Grow: Form small groups of 4-6 students. This multiplies your hourly income. Advertise in schools, churches, and parent WhatsApp groups. Create simple study materials and practice tests.

Step 3 - Creative Expansion: Specialize in exam preparation (JAMB, WAEC, SAT, GCSE). Create video lessons for YouTube or TikTok. Offer online tutoring for students in other cities. Partner with schools for after-school programs. Eventually, hire other tutors and take a commission.

Education is the one investment that always pays returns. Parents will always spend on their children's future.''',
        'industry': 'education',
        'market_demand': 93,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 6000,
        'profit_range_max': 30000,
        'monthly_revenue_min': 800,
        'monthly_revenue_max': 3000,
        'startup_cost_min': 0,
        'startup_cost_max': 500,
        'time_to_revenue': 0,
        'time_to_profit': 1,
        'growth_potential': 80,
        'why_now': 'Exam pressure is increasing globally. Parents invest more in supplementary education. Online tools make scaling easier than ever.',
        'steps_to_start': 'Choose your best 2-3 subjects\nOffer to tutor 2-3 students for free first\nGet results and testimonials\nSet your hourly rate\nAdvertise in schools and parent groups\nForm small groups of 4-6 to earn more',
        'key_metrics': 'How many students you teach per week\nHow much you earn per hour\nHow much students improve\nHow many new students come from referrals',
        'strategies': '''Start with people you know - no marketing needed
Track and share student progress with parents
Offer a free first trial class
Specialize in exam preparation
Create simple study materials
Build a parent WhatsApp group for updates''',
        'getting_started_guide': '''Week 1: Choose 2-3 subjects you are strongest in. Find 2-3 students (younger siblings, neighbors' children, friends' kids). Offer to tutor them for free for 2 sessions to build trust and test your teaching style.

Week 2: Start charging a modest fee ($5-15/hour depending on your area). Create a simple lesson plan for each subject. Use free resources: textbooks, Khan Academy, YouTube tutorials. Send parents a brief progress report after each session.

Week 3: Ask each parent for one referral. Create a WhatsApp group for parents to share updates. Post educational tips and resources on WhatsApp status. Approach a local school about offering after-school tutoring.

Week 4: Form small groups of 3-4 students to increase your hourly earnings. Create practice test materials. Set a fixed weekly schedule. Start an Instagram page sharing study tips. Offer a free trial class to attract new students through referrals.''',
        'market_guide': '''Who buys: Parents (they pay), students (they attend), adult learners for professional skills, school leavers preparing for exams, university students needing help, professionals wanting new skills.

What they pay: $5-15/hour for individual tutoring, $3-8/hour per student in group sessions, $50-200 for exam prep packages (4-8 weeks), $20-50 for online courses, $100-500 for intensive bootcamps.

Where to find them: Schools (approach teachers and parents directly), churches and mosques (parent communities), WhatsApp parent groups, Facebook education groups, community centers, university notice boards, tutoring platforms like Wyzant and Preply.

Revenue streams: Individual tutoring (high rate, low volume), group tutoring (lower rate, higher volume), exam preparation courses (seasonal, high demand), online video courses (passive income), educational materials and worksheets (digital products), corporate training.

Pricing tip: Start low ($5-8/hour) to build clientele, then raise to $10-15/hour as you get results and testimonials. Group sessions multiply your income: 4 students at $5/hour = $20/hour for you.''',
        'marketing_guide': '''Getting first 10 customers: Offer 2 free trial sessions to 5 students. Ask parents to spread the word. Put up flyers at schools, libraries, and community centers. Join parent WhatsApp groups and offer a free study tips session.

Keeping them: Send parents a monthly progress report showing improvement. Use fun teaching methods (games, quizzes, visual aids). Give homework help between sessions via WhatsApp. Celebrate student achievements publicly (with permission).

Low-cost tactics: Create a "Free Study Tips" PDF and share in WhatsApp groups. Offer a "Bring a Classmate" discount. Post educational content on Instagram and TikTok (short math tricks, grammar tips). Partner with schools for after-school programs. Offer free SAT/JAMB preparation webinars. Create a Google Business Profile for your tutoring service.''',
        'growth_guide': '''Scaling steps:
1. Form groups of 4-6 students to multiply hourly income
2. Hire 2-3 other tutors and pay them a commission (60/40 split)
3. Create online courses for passive income ($10-30 each)
4. Specialize in exam preparation (JAMB, WAEC, SAT, GCSE)
5. Partner with schools for after-school programs
6. Create and sell study materials and practice tests
7. Open a small tutoring center for in-person sessions

Mindset: Teaching is one of the most scalable businesses - your knowledge has no cost to reproduce. Start with 1-on-1 to perfect your method, then group to multiply income. Results are your best marketing: when students improve, parents tell everyone. Track each student's progress with simple metrics. Don't spread yourself too thin - specialize in 2-3 subjects where you get the best results. Online courses can become passive income while you sleep. Most tutors become profitable within the first month because there is zero overhead.''',
        'resources_guide': '''Equipment: Whiteboard and markers ($15-30), study desk and chairs (use existing furniture), textbooks for reference ($20-50), printer for worksheets ($50-100), internet access ($20-30/month for online resources). Total startup: $55-130. For online: webcam and microphone ($20-50).

Supplies: Printed worksheets and practice tests ($10-20/month), stationery for demonstrations, educational posters for your teaching space ($5-10), notebooks for students ($2-5 each if you sell them).

Where to buy: Bookstores for textbooks, Amazon for teaching aids and whiteboards, printing shops for worksheets (or print at home), online for educational apps and tools.

Permits/licenses: Business registration ($20-50), teaching certification (optional but builds credibility, $50-200 for online courses), tutoring license may be required in some areas for formal centers.

Training: Khan Academy and Coursera for teaching methods (free), YouTube teaching channels, online courses on pedagogy and learning styles ($10-30), local teacher training programs. The best training is teaching regularly and improving your method.''',
        'icon': 'school',
    },
    {
        'title': 'Barbershop / Hair Salon',
        'description': 'Start cutting hair for friends and family - then open a shop and build a grooming brand.',
        'long_description': '''Hair is a universal need. People need haircuts every 2-4 weeks. You don't need a shop to start - many great barbers learned by cutting friends' hair. The skill is learnable, the demand is constant, and the margins are excellent.

Step 1 - Your Comfort Zone: Practice on family and friends. Watch YouTube tutorials. Master 3-5 popular styles. Offer free cuts to build confidence and a portfolio.

Step 2 - Grow: Find a spot near a busy area. Start with basic tools - clippers, scissors, a chair. Charge affordable prices. Be consistent with timing and quality. Build a loyal clientele through word of mouth.

Step 3 - Creative Expansion: Offer a loyalty card (10th cut free). Add beard grooming and styling. Create Instagram content showing your best work. Offer mobile barber service for events and weddings. Sell hair products (oil, gel, shampoo) as add-on revenue. Eventually, hire barbers and earn from their work.

A clean haircut changes how people feel about themselves. That's why they'll always come back.''',
        'industry': 'fashion',
        'market_demand': 94,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 10000,
        'profit_range_max': 50000,
        'monthly_revenue_min': 1500,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 500,
        'startup_cost_max': 5000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 75,
        'why_now': 'Grooming spending is increasing globally. Social media drives demand for stylish hair. Subscription models are gaining popularity.',
        'steps_to_start': 'Practice on friends and family\nWatch YouTube tutorials for popular styles\nMaster 3-5 styles before going pro\nFind a spot near a busy area\nStart with basic tools ($200-500)\nBuild a loyal client base through quality',
        'key_metrics': 'How many clients you serve per day\nHow much each client pays\nHow many come back regularly\nHow many refer their friends',
        'strategies': '''Start cutting for friends - no shop needed
Be consistent with quality and timing
Offer a loyalty card (10th cut free)
Post before/after photos on social media
Keep the shop clean and welcoming
Offer appointments via WhatsApp''',
        'getting_started_guide': '''WEEK 1-2: Practice on family and friends. Watch YouTube tutorials for popular styles (fade, taper, low cut, line up). Master 3-5 styles before charging money.

WEEK 3: Offer free haircuts to 5-10 people. Take before/after photos. Get honest feedback on your speed and quality.

WEEK 4: Start charging. Set prices based on what barbers in your area charge. Find a spot near a busy area — bus stop, market, or estate entrance.

KEY ACTIONS:
- Buy basic tools: clippers, scissors, comb, cape, mirror ($100-200)
- Practice until you can cut one style in 15-20 minutes
- Set a consistent schedule (same hours, same days)
- Keep your tools clean and sanitized
- Create a simple booking system (WhatsApp or notebook)''',
        'market_guide': '''WHO BUYS:
- Men and boys who need regular haircuts (every 2-4 weeks)
- Office workers who want to look professional
- Students who want trendy styles
- Families (fathers and sons)
- Event attendees (weddings, parties)

WHAT THEY PAY:
- Basic haircut: $3-8
- Fade/taper cut: $5-12
- Beard trim: $2-5
- Haircut + beard: $5-15
- Premium styling: $10-20
- Home service: $10-20 (premium convenience)

WHERE TO FIND THEM:
- Near bus stops and market areas
- Residential estates and neighborhoods
- Schools and universities
- Offices and commercial areas
- Social media (Instagram, WhatsApp)

REVENUE STREAMS:
- Haircuts (main income, high volume)
- Beard grooming (add-on, easy extra income)
- Hair products (oil, gel, shampoo — 50-100% markup)
- Home service for events (premium pricing)
- Barbershop space rental (when you hire others)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Cut hair for 5-10 friends for free. Get their honest feedback.
2. Take before/after photos. Post on WhatsApp and Instagram.
3. Ask each client to bring 1 friend on their next visit.
4. Set up near a busy area during peak hours (Saturday mornings).
5. Offer a "first cut 20% off" deal to reduce risk for new clients.

KEEPING CLIENTS COMING BACK:
- Always deliver the same quality every time
- Be on time — if you say 10am, start at 10am
- Remember each client's preferred style
- Keep the shop area clean and welcoming
- Offer a loyalty card (10th cut free)

LOW-COST MARKETING:
- WhatsApp status: post before/after photos daily
- Instagram: show your best work and the process
- Referral: "Bring a friend, you both get 10% off"
- Simple sign/banner at your barber spot
- Partner with local events (weddings, parties)''',
        'growth_guide': '''SCALING FROM FRIENDS TO SHOP:

Step 1 — Find a Spot ($100-300/month rent):
Once you're cutting 3-5 hairs daily, a proper spot is worth the rent. Choose a busy area with foot traffic. Start small — one chair is enough.

Step 2 — Build Your Client Base:
Focus on consistency. Same quality, same time, every day. Word of mouth is your best marketing. Aim for 5+ clients per day.

Step 3 — Add Services:
Once clients trust you, add beard trimming, hot towel shaves, and hair washing. These add $2-5 per client with minimal extra time.

Step 4 — Sell Products:
Stock hair oil, gel, shampoo, and pomade. These have 50-100% markup. Clients who buy a haircut often buy products too.

Step 5 — Hire Barbers:
When you're fully booked, hire 1-2 barbers. Pay them a commission (60-70% of what they earn). You earn from their work plus product sales.

MINDSET: Barbering is a relationship business. Your clients trust you with their appearance. Build genuine relationships. Remember their names, their styles, their preferences. That loyalty is worth more than any marketing.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Hair clippers (Wahl, Philips: $50-150)
- Scissors and thinning shears ($20-50)
- Barber chair ($100-300, or start with a regular chair)
- Mirror (wall-mounted or handheld)
- Cape and neck strips ($10-20)
- Combs and brushes ($10-20)
- Disinfectant spray for tools ($5-10)

PRODUCTS TO SELL:
- Hair oil and conditioner
- Hair gel and pomade
- Shampoo and conditioner
- Beard oil and balm
- After-shave and moisturizer
- Buy from wholesale suppliers (50-100% markup)

SHOP SETUP:
- Rent a small space in a busy area
- Minimum 100 sq ft for one barber station
- Good lighting is essential
- Clean, welcoming atmosphere
- Music and comfortable seating for waiting clients

PERMITS AND LICENSES:
- Business registration (check local requirements)
- Barber's license (some areas require this)
- Shop license for commercial space
- Health and safety compliance

TRAINING RESOURCES:
- YouTube: "barber tutorials" and "fade techniques"
- Online: Udemy barbering courses
- Local barber schools (some offer short courses)
- Apprenticeship with an experienced barber (best learning)''',
        'icon': 'content_cut',
    },
    {
        'title': 'Delivery & Courier Service',
        'description': 'Start delivering for friends and local shops - then build a delivery network across your city.',
        'long_description': '''E-commerce and food delivery are exploding worldwide. Even outside major cities, people want things delivered. You can start with a bike and a phone. The business model is simple: charge per delivery.

Step 1 - Your Comfort Zone: Deliver for friends and family first. Help them send packages to others. Charge a small fee. Partner with 2-3 local restaurants or shops to handle their deliveries.

Step 2 - Grow: Get more merchant partners. Hire 1-2 riders. Create a simple tracking system (WhatsApp status updates work). Set clear delivery zones and pricing.

Step 3 - Creative Expansion: Offer same-day delivery guarantee. Create subscription delivery for regular customers. Partner with e-commerce sellers. Add cold-chain delivery for food and drinks. Eventually, build a branded delivery app or use existing platforms.

Delivery is the backbone of modern commerce. Every shop, restaurant, and customer needs someone to move things.''',
        'industry': 'logistics',
        'market_demand': 91,
        'ease_of_entry': 'easy',
        'risk_level': 'medium',
        'profit_range_min': 8000,
        'profit_range_max': 35000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 4000,
        'startup_cost_min': 300,
        'startup_cost_max': 3000,
        'time_to_revenue': 0,
        'time_to_profit': 2,
        'growth_potential': 85,
        'why_now': 'Online shopping and food delivery are growing everywhere. Small businesses need affordable delivery partners. Motorbike delivery is the backbone of commerce in many countries.',
        'steps_to_start': 'Start delivering for friends and family\nPartner with 2-3 local restaurants\nSet flat delivery fees per zone\nCreate a WhatsApp ordering system\nHire 1-2 additional riders\nExpand to more merchants as demand grows',
        'key_metrics': 'How many deliveries you do per day\nHow much you earn per delivery\nHow fast you deliver\nHow many merchants want your service',
        'strategies': '''Start with your own bike - no fleet needed
Be fast and reliable above all
Charge transparent, flat-rate fees
Build relationships with shop owners
Offer same-day delivery guarantee
Use WhatsApp status for delivery tracking''',
        'getting_started_guide': '''WEEK 1: If you have a bike, you're ready. Start delivering for friends and family. Help them send packages, food, or items to others. Charge a small delivery fee ($1-3).

WEEK 2: Visit 5-10 local restaurants and shops. Offer to handle their deliveries. Start with 2-3 who are interested. Set clear pricing per delivery.

WEEK 3-4: Create a simple system: merchant sends order via WhatsApp, you deliver, merchant pays you per delivery. Track everything in a notebook.

KEY ACTIONS:
- Make sure your bike is in good condition (reliable transport is everything)
- Learn the fastest routes in your area
- Set clear delivery zones (don't go too far initially)
- Keep your phone charged — you need it for navigation and communication
- Be fast and reliable — this is your reputation''',
        'market_guide': '''WHO BUYS:
- Restaurants that don't have their own delivery
- Small shops that sell on social media
- Individuals sending packages to others
- Pharmacies delivering medication
- Event organizers needing items moved

WHAT THEY PAY:
- Per delivery (same area): $1-3
- Per delivery (across town): $3-8
- Food delivery commission: 10-15% of order value
- Urgent/same-day delivery: 2x normal price
- Subscription (monthly delivery): $30-50

WHERE TO FIND THEM:
- Restaurant areas and food markets
- Shopping districts and commercial areas
- Social media (Facebook groups, WhatsApp)
- Online marketplaces (Jumia, eBay sellers)
- Pharmacy districts

REVENUE STREAMS:
- Per-delivery fees (main income)
- Restaurant delivery commissions
- Package delivery for individuals
- Subscription delivery for regular customers
- Urgent delivery premium (higher fees for speed)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 MERCHANTS:
1. Visit 10 local restaurants and shops. Introduce yourself.
2. Offer the first week of deliveries free — no risk for them.
3. Show them you're reliable — deliver on time, every time.
4. Ask for feedback and adjust your service.
5. Once they trust you, set a permanent delivery fee.

GETTING MORE DELIVERY ORDERS:
- Join local business WhatsApp groups
- Post on Facebook Marketplace: "Reliable delivery service in [area]"
- Ask merchants to recommend you to their customers
- Offer a referral bonus to merchants who bring new clients
- Put your number on delivery bags/receipts

KEEPING MERCHANTS COMING BACK:
- Always deliver on time
- Handle packages with care (no damage, no spills)
- Communicate clearly: "Picked up, on my way"
- Be available during peak hours (lunchtime, dinner time)
- Fix mistakes immediately (re-deliver or refund)''',
        'growth_guide': '''SCALING FROM 1 RIDER TO A FLEET:

Step 1 — Get More Merchants:
Visit 20-30 local businesses. Offer reliable delivery at competitive rates. Aim for 5-10 regular merchants who use you daily.

Step 2 — Hire Your First Rider ($200-400/month):
When you can't handle all deliveries alone, hire someone. They use their own bike (or yours). Start with part-time, move to full-time.

Step 3 — Set Delivery Zones:
Divide your area into zones with flat-rate pricing. "Zone A: $2, Zone B: $4, Zone C: $6." This makes pricing simple and predictable.

Step 4 — Create a Simple Tracking System:
Use WhatsApp groups — merchants post orders, riders confirm pickups and deliveries. This builds trust and transparency.

Step 5 — Build a Network:
As demand grows, add more riders. Aim for 5-10 riders covering different zones. You become the manager — dispatching, quality control, merchant relationships.

MINDSET: Delivery is a speed and reliability business. Every minute counts. The faster and more reliable you are, the more merchants will use you. Consistency beats speed — always deliver intact.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Motorbike or bicycle (essential)
- Phone with GPS/maps (for navigation)
- Insulated delivery bag for food ($20-40)
- Regular delivery bag/backpack ($10-30)
- Phone charger (portable battery, $10-20)
- Rain gear (for bad weather deliveries)

PARTNERING WITH MERCHANTS:
- Visit restaurants, pharmacies, and shops directly
- Offer first week free to build trust
- Set clear terms: delivery fee, payment schedule, zones
- Get a simple written agreement (even just WhatsApp messages)
- Start with 2-3 merchants and expand

PERMITS AND LICENSES:
- Business registration (check local requirements)
- Rider license/permit (some areas require this)
- Insurance for delivery vehicle (recommended)
- No special permits needed for basic courier work

TECHNOLOGY:
- WhatsApp Business (free, for merchant communication)
- Google Maps (free, for navigation)
- Simple spreadsheet (for tracking deliveries and payments)
- Social media pages (for marketing)

SAFETY TIPS:
- Always wear a helmet
- Keep your phone mounted safely (not in hand while riding)
- Don't speed — being late is better than being dead
- Carry a basic first aid kit
- Know the fastest routes, not just the shortest''',
        'icon': 'delivery_dining',
    },
    {
        'title': 'Urban Farming & Market Gardening',
        'description': 'Start growing herbs and vegetables in your backyard - then sell to restaurants and neighbors.',
        'long_description': '''You don't need a farm to grow food. A backyard, a balcony, or even a windowsill can produce high-value crops. Microgreens can be grown in a closet and sell for $20-40 per kg. Herbs like basil, mint, and spring onions grow fast and sell well.

Step 1 - Your Comfort Zone: Start with 3-5 pots of herbs or microgreens. Grow them on your balcony or windowsill. Sell to neighbors and friends. Offer a weekly "fresh greens" delivery.

Step 2 - Grow: Expand to a small plot or vertical rack system. Grow higher-value crops (lettuce, tomatoes, peppers). Partner with 2-3 local restaurants for regular supply.

Step 3 - Creative Expansion: Start a "weekly fresh box" subscription. Offer organic/pesticide-free as a premium selling point. Create a WhatsApp group for your farm customers. Teach others to grow and sell starter plants. Eventually, supply supermarkets and open a farm shop.

Fresh produce demand is growing faster than supply in most cities. Local farming is the future of food.''',
        'industry': 'food',
        'market_demand': 82,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 5000,
        'profit_range_max': 25000,
        'monthly_revenue_min': 500,
        'monthly_revenue_max': 3000,
        'startup_cost_min': 200,
        'startup_cost_max': 2000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 80,
        'why_now': 'Food security concerns are rising globally. Farm-to-table is a growing trend. Hydroponics and vertical farming make urban agriculture viable with minimal space.',
        'steps_to_start': 'Start with 3-5 pots of herbs on your balcony\nGrow what you know and eat\nSell to neighbors and friends\nOnce confident, approach local restaurants\nExpand to a small plot or vertical rack\nBuild a weekly delivery schedule',
        'key_metrics': 'How much you harvest per week\nHow much you earn per square meter\nHow many customers you serve\nHow many keep coming back',
        'strategies': '''Start with pots on your balcony - no farm needed
Grow high-value, fast-growing crops only
Build direct relationships with restaurants
Offer a weekly fresh box subscription
Use organic/pesticide-free as a selling point
Document your growing process on social media''',
        'getting_started_guide': '''WEEK 1-2: Start with 3-5 pots of herbs (basil, mint, spring onions, parsley, chili). Use quality soil and seeds. Place on a sunny balcony or windowsill.

WEEK 3-4: Watch them grow. Water daily. Harvest when ready. Share with neighbors and friends. Get their feedback on taste and freshness.

MONTH 2: Start selling. Offer to neighbors, friends, and at local markets. Set a price: bunch of herbs $1-2, bag of microgreens $3-5.

KEY ACTIONS:
- Start with herbs that grow fast (basil, mint, spring onions)
- Use quality compost and organic fertilizer
- Water consistently — herbs need regular moisture
- Harvest in the morning for maximum freshness
- Take photos of your produce and share on WhatsApp''',
        'market_guide': '''WHO BUYS:
- Home cooks who want fresh herbs and vegetables
- Restaurants and cafes (regular bulk orders)
- Health-conscious individuals
- Market traders (resell your produce)
- Families wanting fresh, local food

WHAT THEY PAY:
- Bunch of herbs (basil, mint): $1-2
- Bag of microgreens: $3-5
- Bag of mixed salad greens: $3-6
- Kilogram of tomatoes/peppers: $2-5
- Weekly fresh box subscription: $10-20

WHERE TO FIND THEM:
- Neighbors and friends (start here)
- Local markets and farmer's markets
- Restaurants and cafes (approach chefs directly)
- Social media (Instagram, WhatsApp groups)
- Health food stores and organic shops

REVENUE STREAMS:
- Direct sales to neighbors (quick cash)
- Restaurant supply contracts (steady monthly income)
- Weekly fresh box subscriptions (predictable revenue)
- Market stalls (weekend income)
- Starter plants and seeds (sell to other gardeners)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CUSTOMERS:
1. Grow your first harvest. Share with 5 neighbors for free.
2. Ask them to tell their friends. Offer a "first box" discount.
3. Post photos on WhatsApp: "Fresh herbs from my garden — order now."
4. Visit 3-5 local restaurants and offer free samples to the chef.
5. Set up a small stall at a local market on weekends.

KEEPING CUSTOMERS COMING BACK:
- Deliver fresh, clean produce every time
- Be consistent — same quality, same schedule
- Ask customers what they want to buy next season
- Send a weekly menu on WhatsApp: what's available this week
- Handle complaints by replacing the produce immediately

LOW-COST MARKETING:
- WhatsApp status: post garden photos and harvest updates
- Instagram: show the growing process (people love farm content)
- Referral: "Refer a friend, get a free herb bunch"
- Partner with restaurants (they mention you to customers)
- Attend local farmer's markets for visibility''',
        'growth_guide': '''SCALING FROM POTS TO PLOT:

Step 1 — Expand to a Small Plot ($100-500):
Rent a small piece of land (100-500 sq ft). Grow higher-value crops: lettuce, tomatoes, peppers, cucumbers. You can earn 5-10x more per square meter than herbs.

Step 2 — Build a Vertical Rack System:
Vertical farming multiplies your growing space. Use shelves or racks with grow lights. Grow microgreens and herbs year-round, regardless of weather.

Step 3 — Restaurant Contracts:
Approach 5-10 restaurants. Offer weekly supply of fresh herbs and greens. One restaurant can buy $50-200 worth of produce per week.

Step 4 — Weekly Fresh Box Subscription:
"Pay $15/week, get a box of fresh seasonal produce." Subscriptions give you guaranteed income and reduce waste.

Step 5 — Hire and Expand:
When demand exceeds your capacity, hire helpers. Expand to more growing space. Build a delivery network. You become the farm manager.

MINDSET: Urban farming is patient work. Plants take time to grow. Focus on high-value crops that grow fast and sell well. Consistency and freshness are your competitive advantage over supermarkets.''',
        'resources_guide': '''SEEDS AND PLANTS:
- Local nurseries and garden centers
- Online seed suppliers (Jumia, Amazon)
- Save seeds from your best plants (free!)
- Join local gardening groups for seed swaps

EQUIPMENT NEEDED:
- Pots and containers ($10-30 each)
- Quality soil and compost ($20-50)
- Watering can or hose ($10-20)
- Garden tools: trowel, pruners, gloves ($20-30)
- Vertical rack or shelves ($50-100 for DIY)
- Grow lights (optional, for indoor growing, $30-50)

GROWING SUPPLIERS:
- Wholesale agricultural suppliers (cheapest for bulk)
- Online: seeds, fertilizer, pest control
- Local farmers (share tips and supplies)
- Hardware stores (for irrigation supplies)

PERMITS AND LICENSES:
- Check local zoning laws for urban farming
- Some areas require permits for selling produce
- Health certification for restaurant supply (in some areas)
- No permits needed for small-scale home growing

TRAINING RESOURCES:
- YouTube: "urban farming for beginners"
- YouTube: "hydroponics setup tutorial"
- Free courses: Coursera "Sustainable Agriculture"
- Local agricultural extension services
- Gardening groups on Facebook and WhatsApp''',
        'icon': 'yard',
    },
    {
        'title': 'Event Planning & Catering',
        'description': 'Start catering office lunches - then grow into weddings, parties, and full event management.',
        'long_description': '''Every culture celebrates events, and every celebration needs food and coordination. You don't need to start with weddings. Start with what's simple - office lunch catering, birthday party food, small gatherings.

Step 1 - Your Comfort Zone: Offer to cook for a friend's birthday party or office lunch. Charge per plate. Focus on taste, presentation, and reliability. Get photos of your food and testimonials from happy clients.

Step 2 - Grow: Partner with a venue or event space. Create all-inclusive packages (food + drinks + setup). Build a network of vendors (decorators, DJs, photographers).

Step 3 - Creative Expansion: Offer themed event packages (traditional, garden party, kids' birthday). Create a "DIY catering" option where you deliver food and the client sets up. Start a "monthly office lunch" contract for businesses. Build an Instagram portfolio showcasing your events.

People celebrate every day somewhere in the world. If you can make their celebration delicious and stress-free, they'll pay well.''',
        'industry': 'food',
        'market_demand': 86,
        'ease_of_entry': 'medium',
        'risk_level': 'medium',
        'profit_range_min': 12000,
        'profit_range_max': 60000,
        'monthly_revenue_min': 1500,
        'monthly_revenue_max': 8000,
        'startup_cost_min': 1000,
        'startup_cost_max': 8000,
        'time_to_revenue': 1,
        'time_to_profit': 4,
        'growth_potential': 82,
        'why_now': 'Event spending is recovering and growing post-pandemic. People want professional event planners, not just food vendors. Corporate events are a stable revenue source.',
        'steps_to_start': 'Cook for a friend party or office lunch\nCharge per plate and get feedback\nTake photos of your food\nBuild a simple menu of crowd-pleasing dishes\nPartner with event vendors\nOffer all-inclusive packages',
        'key_metrics': 'How many events you cater per month\nHow much you earn per event\nYour food cost vs revenue\nHow many clients refer others',
        'strategies': '''Start with office lunches - low risk, high volume
Offer tasting sessions for new clients
Build a preferred vendor list
Create Instagram-worthy presentations
Offer payment plans for large events
Document every event with photos''',
        'getting_started_guide': '''WEEK 1-2: Cook for a friend's party or office lunch. Charge per plate ($3-8 depending on menu). Focus on taste, presentation, and reliability.

WEEK 3-4: Take photos of your food and the event. Get testimonials from happy clients. Build a simple menu of 5-10 crowd-pleasing dishes.

MONTH 2: Approach 3-5 offices about lunch catering. Offer a "first order discount." Set up a regular lunch delivery schedule.

KEY ACTIONS:
- Practice your 5 best dishes until they're perfect
- Calculate cost per plate (ingredients + packaging)
- Price at 3-4x your ingredient cost
- Build relationships with reliable suppliers
- Create a simple booking form (WhatsApp or paper)''',
        'market_guide': '''WHO BUYS:
- Offices needing lunch for meetings and staff
- Families celebrating birthdays, weddings, christenings
- Companies hosting events and workshops
- Churches and mosques for events
- Schools for special days and graduations

WHAT THEY PAY:
- Office lunch (per plate): $3-8
- Birthday party (50 guests): $150-400
- Wedding catering (100 guests): $500-2000
- Corporate event (per plate): $5-15
- Small gathering (10-20 people): $50-150

WHERE TO FIND THEM:
- Office buildings (visit HR departments)
- Event venues and halls
- Church and mosque communities
- Social media (Instagram, Facebook)
- Referrals from past clients (best source)

REVENUE STREAMS:
- Office lunch catering (steady weekly income)
- Birthday and party catering (seasonal, high margin)
- Wedding catering (high value, requires reputation)
- Corporate events (regular contracts)
- Food delivery for small gatherings''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Cater a friend's party or office lunch. Do an excellent job.
2. Take photos of the food and event. Get testimonials.
3. Post on WhatsApp: "Catering services — affordable, delicious, reliable."
4. Visit 5 office buildings and offer a free tasting to HR departments.
5. Ask every client to refer 1 person.

KEEPING CLIENTS COMING BACK:
- Always deliver on time — events can't wait
- Food must taste amazing and look beautiful
- Handle complaints immediately (replace food, refund)
- Remember each client's preferences
- Send a follow-up message after every event

LOW-COST MARKETING:
- WhatsApp status: post food photos from every event
- Instagram: showcase your best presentations
- Referral: "Refer a friend, get 10% off your next event"
- Partner with event venues (they recommend you)
- Offer free tasting sessions for new clients''',
        'growth_guide': '''SCALING FROM OFFICE LUNCHES TO WEDDINGS:

Step 1 — Office Lunch Contracts:
Approach 5-10 offices about weekly lunch delivery. One office of 20 staff can give you 100 meals per week. That's steady, predictable income.

Step 2 — Birthday and Party Catering:
Once you have office lunches as your base, add party catering. Start with small events (20-50 guests). Build your portfolio.

Step 3 — Build a Vendor Network:
Partner with decorators, DJs, photographers, and venue owners. Create all-inclusive packages. You handle food, they handle everything else.

Step 4 — Wedding Catering:
This is the highest-value service. Build your reputation with small events first. When you're ready, offer wedding packages ($500-2000+).

Step 5 — Hire a Team:
When demand exceeds your capacity, hire cooks, servers, and delivery staff. You become the event manager — planning, coordinating, and overseeing.

MINDSET: Catering is a reputation business. One amazing event brings 10 new clients. One bad event can hurt your reputation. Focus on quality, reliability, and presentation. Every event is your advertisement.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Large cooking pots and pans ($100-300)
- Food warmers and chafing dishes ($50-100)
- Serving trays and utensils ($30-50)
- Transport coolers for food ($20-50)
- Disposable packaging for delivery ($50-100/month)
- Tablecloths and decorations (rent or buy, $50-100)

SUPPLIERS:
- Wholesale food markets (cheapest for bulk)
- Direct from farmers (fresh produce)
- Online: packaging, disposables, equipment
- Build relationships with 3-5 reliable suppliers

PERMITS AND LICENSES:
- Food handler's health certificate (essential)
- Business registration
- Food safety certification (recommended)
- Event venue licenses (if operating from a venue)

VENDOR NETWORK:
- Decorators and event planners
- DJs and musicians
- Photographers and videographers
- Venue owners and managers
- Transport companies (for large events)

TRAINING RESOURCES:
- YouTube: "catering business setup"
- YouTube: "event planning for beginners"
- Free courses: Coursera "Food and Beverage Management"
- Local catering groups on Facebook
- Assist at events to learn before starting your own''',
        'icon': 'celebration',
    },
    {
        'title': 'Digital Marketing Agency',
        'description': 'Start managing social media for a local shop - then build an agency serving businesses worldwide.',
        'long_description': '''Millions of small businesses have no idea how to market online. If you understand Instagram, Facebook, and basic design, you can charge $200-1000/month per client. Start with ONE business.

Step 1 - Your Comfort Zone: Offer to manage social media for a friend's business for free. Post content, respond to comments, run a small ad. Show them the results (more followers, more inquiries). Then start charging.

Step 2 - Grow: Create monthly packages ($200-500/mo). Get 3-5 paying clients. Build a portfolio showing before/after results. Hire a freelancer for design work.

Step 3 - Creative Expansion: Specialize in one industry (restaurants, salons, gyms). Offer Google Business optimization as an add-on. Create case studies showing ROI. Build a content calendar template system. Eventually, offer full branding packages (logo + website + social media).

Every business needs an online presence. Most business owners are too busy to do it themselves. That's your opportunity.''',
        'industry': 'creative',
        'market_demand': 89,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 15000,
        'profit_range_max': 80000,
        'monthly_revenue_min': 2000,
        'monthly_revenue_max': 10000,
        'startup_cost_min': 100,
        'startup_cost_max': 1000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 88,
        'why_now': 'Every business needs an online presence. Most small business owners are too busy to do it themselves. AI tools make content creation faster and cheaper.',
        'steps_to_start': 'Manage social media for a friend business (free)\nShow them the results\nStart charging once you prove value\nCreate monthly packages ($200-500/mo)\nGet 3-5 paying clients\nBuild a portfolio of results',
        'key_metrics': 'How many clients you serve\nHow much each client pays monthly\nHow much you grow their social media\nHow many clients stay long-term',
        'strategies': '''Start with ONE business for free
Specialize in one industry for expertise
Show measurable results (followers, engagement, sales)
Offer a free audit to attract clients
Bundle social media + Google Business + basic website
Create monthly performance reports''',
        'getting_started_guide': '''WEEK 1: Learn the basics — Canva for design, Meta Business Suite for ads, Google Analytics basics. Free courses on YouTube and Coursera.

WEEK 2: Offer to manage social media for 1 friend's business for free. Post 3-4 times per week. Engage with comments and messages.

WEEK 3-4: Track results: followers gained, engagement rate, inquiries received. Share these results with the business owner. Start charging for your service.

KEY ACTIONS:
- Learn Canva (free) for creating graphics
- Learn Meta Business Suite for running Facebook/Instagram ads
- Study what successful businesses in your area post
- Create a content calendar (what to post, when)
- Set clear expectations: posting frequency, response time, reporting''',
        'market_guide': '''WHO BUYS:
- Small businesses with no online presence
- Restaurants and cafes
- Salons, barbershops, and beauty businesses
- Gyms and fitness studios
- Retail shops selling on social media

WHAT THEY PAY:
- Social media management: $200-500/month
- Content creation (posts only): $100-300/month
- Ad management: $100-300/month + ad budget
- Google Business optimization: $50-100 (one-time)
- Full branding package: $500-2000

WHERE TO FIND THEM:
- Local business areas and markets
- Facebook business groups
- LinkedIn (for professional services)
- Referrals from existing clients (best source)
- Instagram DMs to businesses with poor social media

REVENUE STREAMS:
- Monthly retainer fees (main income)
- Ad management fees (10-20% of ad spend)
- Content creation packages
- Website design and management
- Training workshops for business owners''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Manage social media for 1-2 businesses for free. Get results.
2. Create a portfolio showing before/after results.
3. Post your own content about digital marketing tips.
4. Visit local businesses and offer a free social media audit.
5. Ask each client to refer 1 business owner.

KEEPING CLIENTS COMING BACK:
- Report results monthly (followers, engagement, inquiries)
- Always be proactive (suggest new ideas, trends)
- Respond to client messages within 24 hours
- Show ROI — connect social media to their actual sales
- Adapt your strategy based on what works

LOW-COST MARKETING:
- LinkedIn: post marketing tips and case studies
- Instagram: showcase your work and results
- Referral: "Refer a business, get 1 month free"
- Free workshops at business associations
- Partner with web designers and photographers''',
        'growth_guide': '''SCALING FROM FREELANCER TO AGENCY:

Step 1 — Create Packages ($200-500/month):
Standardize your service into clear packages. "Basic: 8 posts/month. Standard: 12 posts + 1 ad. Premium: 20 posts + 2 ads + analytics."

Step 2 — Get 3-5 Paying Clients:
Focus on results. One client with great results brings 3 more. Build case studies: "We grew [business] from 200 to 2000 followers in 3 months."

Step 3 — Specialize in One Industry:
Choose one industry (restaurants, salons, gyms). Become the expert. Specialization commands higher prices and faster results.

Step 4 — Hire Freelancers:
When demand exceeds your capacity, hire freelancers for design, writing, and ad management. You manage the client relationship and strategy.

Step 5 — Build a Team:
Hire full-time staff for content creation, client management, and ad operations. You focus on sales and strategy. Scale to 10+ clients.

MINDSET: Digital marketing is a results business. Clients pay for results, not activity. Focus on measurable outcomes: followers, engagement, leads, sales. Show ROI every month.''',
        'resources_guide': '''FREE TOOLS:
- Canva (graphic design, free tier)
- Meta Business Suite (Facebook/Instagram management, free)
- Google Analytics (website analytics, free)
- Google Business Profile (local SEO, free)
- Buffer/Later (social media scheduling, free tier)
- ChatGPT (content ideas and copywriting)

PAID TOOLS (when you grow):
- Adobe Creative Suite ($50/month) — for professional design
- Hootsuite or Sprout Social ($50-100/month) — for scheduling
- SEMrush or Ahrefs ($100/month) — for SEO research
- Mailchimp (free tier for email marketing)

TRAINING RESOURCES:
- YouTube: "digital marketing for beginners"
- Free courses: Google Digital Garage, HubSpot Academy
- Coursera: "Digital Marketing Specialization"
- Facebook Blueprint (free Meta ads training)
- LinkedIn Learning (free trial)

CLIENT MANAGEMENT:
- Trello or Asana (free project management)
- Google Workspace (free tier for email and docs)
- Zoom (free for client meetings)
- Simple spreadsheet (for tracking results and reporting)

BUSINESS DEVELOPMENT:
- Simple website (WordPress or Carrd, $10-20/month)
- Portfolio of past work (essential for winning clients)
- Case studies with measurable results
- Testimonials from satisfied clients''',
        'icon': 'campaign',
    },
    {
        'title': 'Water Purification & Sachet Water',
        'description': 'Start selling clean water from a small purification setup - then expand to distribution across your area.',
        'long_description': '''Clean water is a basic human need. In many countries, sachet water is the primary drinking water source. In other places, purified/alkaline water is a premium product. The margins are excellent - water is nearly free, and people pay well for clean, safe water.

Step 1 - Your Comfort Zone: Start with a simple water filtration system. Produce sachet or bottled water from home. Sell to neighbors and local shops. Get the required health certifications first - this is non-negotiable.

Step 2 - Grow: Buy a sachet packing machine or water filling machine. Distribute to 50+ shops and offices. Build a delivery network for bulk orders.

Step 3 - Creative Expansion: Brand your water with a unique name and logo. Offer subscription delivery to offices and homes. Add flavored water or alkaline water as premium products. Partner with event organizers for water supply. Supply schools and hospitals for consistent bulk orders.

Water scarcity is increasing globally. People are willing to pay for clean water - it's not optional, it's essential.''',
        'industry': 'manufacturing',
        'market_demand': 96,
        'ease_of_entry': 'medium',
        'risk_level': 'medium',
        'profit_range_min': 15000,
        'profit_range_max': 80000,
        'monthly_revenue_min': 2000,
        'monthly_revenue_max': 10000,
        'startup_cost_min': 3000,
        'startup_cost_max': 20000,
        'time_to_revenue': 2,
        'time_to_profit': 5,
        'growth_potential': 85,
        'why_now': 'Water scarcity is increasing globally. People are willing to pay for clean water. Bottled/packaged water is one of the fastest-growing consumer products worldwide.',
        'steps_to_start': 'Get water quality testing done\nBuy basic purification equipment\nGet health and safety certifications\nStart producing sachet or bottled water\nDistribute to local shops and offices\nBuild a delivery network',
        'key_metrics': 'How many liters you produce daily\nHow many shops stock your water\nYour production cost per liter\nHow many customers reorder',
        'strategies': '''Get all certifications first (non-negotiable)
Start with sachet water (lowest barrier)
Build distribution to 50+ shops
Offer bulk delivery to offices
Brand your water for premium pricing
Partner with schools and hospitals''',
        'getting_started_guide': '''WEEK 1-2: Get your water source tested at a certified lab. You need to know your water quality before purification. Cost: $50-100.

WEEK 3-4: Buy basic water purification equipment (reverse osmosis or UV system). Start small — enough for 100-200 liters per day.

MONTH 2: Get your health and safety certifications. This is non-negotiable — you're selling drinking water. Check your local health department requirements.

MONTH 3: Start producing and selling. Begin with sachet water (cheapest to produce). Sell to neighbors, local shops, and offices.

KEY ACTIONS:
- Get water quality testing done first
- Buy purification equipment from a reputable supplier
- Get ALL required certifications before selling
- Brand your water with a name and logo
- Start small and scale as demand grows''',
        'market_guide': '''WHO BUYS:
- Households who need safe drinking water
- Offices and workplaces
- Schools and hospitals
- Shops and supermarkets (resell to customers)
- Event organizers (weddings, parties, conferences)

WHAT THEY PAY:
- Sachet water (per sachet): $0.05-0.10
- Bottled water (per liter): $0.30-0.80
- Bulk delivery (per 20L container): $1-3
- Monthly office supply: $50-200
- Event supply: $100-500

WHERE TO FIND THEM:
- Local shops and supermarkets (main distribution)
- Offices and commercial buildings
- Schools and hospitals
- Residential estates and neighborhoods
- Social media and WhatsApp

REVENUE STREAMS:
- Sachet water sales (high volume, low margin)
- Bottled water sales (lower volume, higher margin)
- Bulk delivery to offices (steady income)
- School and hospital contracts (monthly income)
- Event supply (seasonal, high value)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CUSTOMERS:
1. Produce your first batch of sachet water. Test quality.
2. Give free samples to 10 local shops. Ask them to stock your water.
3. Visit offices and offer a free trial delivery.
4. Post on WhatsApp: "Pure, clean water — delivered to your door."
5. Ask every customer to tell 1 friend.

KEEPING CUSTOMERS COMING BACK:
- Maintain consistent water quality — never compromise
- Deliver on time, every time
- Keep your branding professional (clean packaging)
- Handle complaints immediately (replace contaminated water)
- Offer loyalty discounts for regular orders

LOW-COST MARKETING:
- WhatsApp status: post production photos and happy customers
- Simple sign/banner at local shops that stock your water
- Referral: "Refer a shop, get a free case of water"
- Partner with event organizers
- Sponsor local events with free water (builds brand)''',
        'growth_guide': '''SCALING FROM HOME PRODUCTION TO FACTORY:

Step 1 — Buy a Sachet Packing Machine ($1000-3000):
Manual or semi-automatic machines can pack 500-1000 sachets per hour. This is the fastest way to scale production.

Step 2 — Build Distribution to 50+ Shops:
Hire 1-2 sales agents to visit shops and take orders. Offer consignment (they pay after selling). Build a delivery schedule.

Step 3 — Add Bottled Water:
Invest in a bottle filling line. Bottled water has higher margins and appeals to offices and homes. Start with 500ml and 1L bottles.

Step 4 — Brand Your Water:
Create a unique brand name, logo, and packaging. Branded water commands 20-50% higher prices than unbranded.

Step 5 — Expand to Bulk and Institutional Sales:
Supply schools, hospitals, and offices with bulk orders. These are steady, monthly contracts that provide predictable income.

MINDSET: Water business is a volume game. Margins per unit are small, but volume makes it profitable. Focus on distribution — the more places that stock your water, the more you sell.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Water purification system (RO or UV: $500-5000)
- Sachet packing machine ($1000-3000)
- Water storage tanks ($100-300)
- Sealing machine ($50-200)
- Packaging materials: sachets, bottles, labels ($200-500/month)
- Delivery vehicle (motorbike or van)

SUPPLIERS:
- Water purification equipment dealers
- Packaging material suppliers (sachets, bottles, labels)
- Wholesale suppliers for containers and crates
- Branding agencies for logo and label design

PERMITS AND LICENSES:
- Water quality testing certification (essential)
- Health department approval (essential)
- Business registration
- Manufacturing license (check local requirements)
- NAFDAC or equivalent food safety certification

TRAINING RESOURCES:
- YouTube: "water purification business setup"
- Online: water treatment courses
- Visit existing sachet water factories
- Join water production groups on Facebook/WhatsApp

QUALITY CONTROL:
- Test water quality regularly (weekly or monthly)
- Keep production area clean and sanitized
- Maintain purification equipment properly
- Document all quality tests for regulatory compliance''',
        'icon': 'water_drop',
    },
    {
        'title': 'Solar Panel Installation & Maintenance',
        'description': 'Start by helping homes switch to solar - then build a full energy services company.',
        'long_description': '''Solar energy is growing everywhere. As electricity costs rise and grid reliability drops, people are switching to solar. You don't need to be an engineer to start - basic installation skills are learnable.

Step 1 - Your Comfort Zone: Get certified as a solar installer (short courses available). Help friends and family install small solar systems (1-3 panels for lights and phone charging). Build your reputation through quality work.

Step 2 - Grow: Partner with solar panel suppliers. Offer complete packages (panels + inverter + battery + installation). Target homes, shops, and small businesses.

Step 3 - Creative Expansion: Offer maintenance contracts (annual check-ups). Create "pay monthly" plans through microfinance partnerships. Specialize in solar for specific needs (shops, churches, schools). Add solar water heaters and solar pumps to your services. Build a referral program - pay customers who bring new clients.

Solar costs have dropped 90% in the last decade. The sun shines on everyone - the opportunity is universal.''',
        'industry': 'energy',
        'market_demand': 88,
        'ease_of_entry': 'medium',
        'risk_level': 'medium',
        'profit_range_min': 15000,
        'profit_range_max': 60000,
        'monthly_revenue_min': 2000,
        'monthly_revenue_max': 8000,
        'startup_cost_min': 2000,
        'startup_cost_max': 10000,
        'time_to_revenue': 2,
        'time_to_profit': 5,
        'growth_potential': 90,
        'why_now': 'Solar costs have dropped 90% in the last decade. Energy prices are rising. Government subsidies make solar affordable for more people.',
        'steps_to_start': 'Get certified as solar installer\nBuy basic tools and test equipment\nHelp friends install small solar systems\nBuild a portfolio of completed installations\nPartner with solar panel suppliers\nOffer maintenance contracts for recurring income',
        'key_metrics': 'How many installations you do per month\nHow big each system is (kW)\nHow much maintenance revenue you earn\nHow many referrals you get',
        'strategies': '''Start with small systems and scale up
Offer financing options through microfinance
Provide free energy assessments
Build a maintenance contract business
Document every installation for your portfolio
Build a referral network with electricians''',
        'getting_started_guide': '''WEEK 1-2: Take an online course in solar installation (Coursera, YouTube, or local training center). Learn the basics: panels, inverters, batteries, wiring.

WEEK 3-4: Buy basic tools: multimeter, wire strippers, drill, screwdrivers ($200-500). Help a friend install a small solar system (1-3 panels for lights and phone charging).

MONTH 2: Document your first installation with photos. Get a testimonial from your friend. Start approaching other homes and shops.

KEY ACTIONS:
- Get certified (even a short online certificate adds credibility)
- Buy quality tools (cheap tools break and cause problems)
- Learn safety protocols (electricity is dangerous)
- Practice on small systems before attempting large ones
- Document every installation for your portfolio''',
        'market_guide': '''WHO BUYS:
- Homeowners tired of power outages
- Shops and businesses needing reliable electricity
- Schools and churches without grid access
- Farms needing solar water pumps
- Estates and housing developments

WHAT THEY PAY:
- Small system (1-3 panels, lights + phone): $200-500
- Medium system (5-10 panels, home): $1000-3000
- Large system (20+ panels, business): $3000-10000
- Maintenance contract (annual): $100-300
- Solar water heater installation: $500-1500

WHERE TO FIND THEM:
- Residential areas (door-to-door or referrals)
- Commercial areas (shops, offices)
- Churches and schools (community projects)
- Social media (Facebook, WhatsApp groups)
- Real estate developers (new housing projects)

REVENUE STREAMS:
- System sales and installation (main income)
- Maintenance contracts (recurring income)
- Battery replacement services
- Solar water heater installation
- Consulting and energy assessments''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Install solar for 2-3 friends at cost or free. Get testimonials.
2. Take photos of completed installations. Share on WhatsApp.
3. Visit homes and shops in areas with frequent power outages.
4. Offer a free energy assessment: "Let me check what solar can save you."
5. Ask each client to refer 1 neighbor.

KEEPING CLIENTS COMING BACK:
- Do excellent, safe installations every time
- Offer annual maintenance contracts
- Follow up after 3 months: "How is your system working?"
- Handle any issues immediately
- Build a reputation for reliability and honesty

LOW-COST MARKETING:
- WhatsApp status: post installation photos
- Facebook: share before/after stories
- Referral: "Refer a client, get $50 off your maintenance"
- Partner with electricians (they refer clients to you)
- Sponsor community events with a solar display''',
        'growth_guide': '''SCALING FROM INSTALLER TO ENERGY COMPANY:

Step 1 — Partner with Suppliers:
Build relationships with 2-3 solar panel suppliers. Get wholesale prices. This lets you offer competitive packages and increase margins.

Step 2 — Offer Complete Packages:
Don't just install — sell the whole system. Panels + inverter + battery + installation. One-stop shop for customers.

Step 3 — Maintenance Contracts:
Offer annual maintenance contracts ($100-300/year). This is recurring income — you check the system once a year and get paid.

Step 4 — Financing Options:
Partner with microfinance institutions. Offer "pay monthly" plans. This makes solar affordable for more people and increases your sales.

Step 5 — Specialize:
Focus on one niche: solar for schools, solar for shops, solar for farms. Specialization builds expertise and reputation.

MINDSET: Solar is a trust business. People are investing $500-5000 in something they don't fully understand. Your job is to educate and reassure. Be honest, be clear, and deliver quality work.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Multimeter ($20-50)
- Wire strippers, pliers, screwdrivers ($30-50)
- Drill and drill bits ($50-100)
- Safety equipment: gloves, goggles, insulated tools ($30-50)
- Ladder ($50-100)
- Vehicle for transporting panels ($varies)

SOLAR EQUIPMENT SUPPLIERS:
- Local solar equipment dealers
- Online: Alibaba, Amazon, specialized solar suppliers
- Direct from manufacturers (for bulk orders)
- Build relationships with 2-3 reliable suppliers

TRAINING RESOURCES:
- YouTube: "solar panel installation tutorial"
- Coursera: "Solar Energy Engineering"
- Local solar training programs
- Online: "Solar Installer Certification" courses
- Join solar installation groups on Facebook/WhatsApp

PERMITS AND LICENSES:
- Solar installer certification (essential for credibility)
- Business registration
- Electrical contractor license (some areas require this)
- Insurance (covers installation damage)

SAFETY:
- Always disconnect power before working
- Use insulated tools
- Follow manufacturer installation guidelines
- Never work alone on rooftop installations
- Keep first aid kit on every job''',
        'icon': 'solar_power',
    },
    {
        'title': 'Plumbing & Electrical Services',
        'description': 'Start with small repair jobs for neighbors - then build a reliable home services business.',
        'long_description': '''Every building has pipes and wires. When they break, people need help immediately. Emergency plumbing and electrical work commands premium prices. The skills are learnable through apprenticeships, and the tools are affordable.

Step 1 - Your Comfort Zone: Learn basic repairs through an apprenticeship or YouTube. Offer to fix small problems for neighbors - a leaky tap, a blown fuse, a blocked drain. Charge modestly and do excellent work.

Step 2 - Grow: Get more skilled through practice and short courses. Carry common parts in your vehicle. Offer emergency call-out services. Build a reputation through reliability and fair pricing.

Step 3 - Creative Expansion: Offer maintenance contracts for buildings and offices. Partner with property managers and real estate agents. Create a simple booking system via WhatsApp. Specialize in one area (plumbing OR electrical) for higher expertise. Eventually, hire apprentices and train them in your standards.

This business can never be outsourced or automated. When a pipe bursts, someone local needs to fix it - that's you.''',
        'industry': 'services',
        'market_demand': 90,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 10000,
        'profit_range_max': 45000,
        'monthly_revenue_min': 1200,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 300,
        'startup_cost_max': 2000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 72,
        'why_now': 'Housing construction is growing worldwide. Existing buildings always need maintenance. Emergency services command premium pricing.',
        'steps_to_start': 'Learn basic skills through apprenticeship\nBuy basic tools ($300-1000)\nFix small problems for neighbors first\nBuild a reputation through quality work\nOffer emergency call-out services\nCarry common parts in your vehicle',
        'key_metrics': 'How many jobs you complete per week\nHow much you earn per job\nHow many clients call you back\nHow many referrals you get',
        'strategies': '''Be available for emergencies (higher margins)
Give clear quotes before starting
Carry common parts in your vehicle
Build relationships with property managers
Offer maintenance contracts for buildings
Specialize in one area for higher expertise''',
        'getting_started_guide': '''WEEK 1-4: Learn basic skills through an apprenticeship or YouTube. Focus on 5 common repairs: fixing a leaky tap, replacing a fuse, unclogging a drain, fixing a running toilet, replacing a light switch.

MONTH 2: Buy basic tools ($300-500). Offer to fix small problems for neighbors at affordable prices. Do excellent work and get feedback.

MONTH 3: Build a list of common parts you need to carry. Visit hardware stores and build relationships with suppliers.

KEY ACTIONS:
- Start with the most common problems (everyone has these)
- Always give a clear quote before starting work
- Carry the most commonly needed parts
- Build a reputation for reliability and fair pricing
- Set up a WhatsApp Business profile for professional communication''',
        'market_guide': '''WHO BUYS:
- Homeowners with plumbing/electrical problems
- Renters (landlord pays, tenant calls)
- Property managers overseeing multiple buildings
- Shops and offices needing maintenance
- New construction needing finishing work

WHAT THEY PAY:
- Minor repair (tap, fuse, drain): $10-30
- Major repair (pipe replacement, rewiring): $50-200
- Emergency call-out (after hours): 2x normal price
- Installation (new fixture, outlet): $20-50
- Monthly maintenance contract: $50-100

WHERE TO FIND THEM:
- Residential areas (door-to-door referrals)
- Property management companies
- Real estate agents (for new tenant repairs)
- Social media (Facebook groups, WhatsApp)
- Hardware stores (they recommend tradespeople)

REVENUE STREAMS:
- Emergency repairs (high margin, urgent)
- Scheduled maintenance (steady income)
- Installation work (new construction, renovations)
- Maintenance contracts (recurring monthly income)
- Parts markup (20-50% on materials used)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Fix small problems for 5 neighbors at a discount.
2. Ask each to refer 1 person. Offer them a discount for referrals.
3. Post on WhatsApp: "Reliable plumber/electrician — affordable rates."
4. Visit property managers and offer to handle their repairs.
5. Put your number on community notice boards.

KEEPING CLIENTS COMING BACK:
- Always arrive on time
- Give clear quotes before starting (no surprises)
- Clean up after every job
- Follow up: "How is everything working?"
- Handle complaints immediately — fix it for free

LOW-COST MARKETING:
- WhatsApp status: post completed jobs (with permission)
- Facebook groups: offer advice and mention your services
- Referral: "Refer a neighbor, get $10 off your next repair"
- Hardware stores: leave your business card
- Partner with property managers (they call you first)''',
        'growth_guide': '''SCALING FROM SOLO TO TEAM:

Step 1 — Specialize in One Area:
Choose plumbing OR electrical. Specialization lets you charge more and work faster. Master one before adding the other.

Step 2 — Emergency Services:
Offer 24/7 emergency call-out. Charge 2x normal rates for after-hours work. This is the most profitable part of the business.

Step 3 — Maintenance Contracts:
Approach property managers and offer monthly maintenance contracts. "Pay $100/month, we handle all repairs." Steady income.

Step 4 — Hire Apprentices:
When demand exceeds your capacity, hire 1-2 apprentices. Train them in your quality standards. They handle routine work while you focus on complex jobs.

Step 5 — Build a Reputation:
As your reputation grows, so does your customer base. Aim to be the person everyone recommends. That's the ultimate marketing.

MINDSET: This is a trade business. Your reputation is everything. Do honest work, charge fair prices, and always clean up. One happy customer tells 10 people. One unhappy customer tells 100.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Basic tool kit: wrenches, pliers, screwdrivers ($100-200)
- Pipe wrench and plumber's tape ($20-30)
- Multimeter for electrical work ($20-50)
- Drill and drill bits ($50-100)
- Torch/flashlight ($10-20)
- Bucket and cleaning supplies ($10-20)

COMMON PARTS TO CARRY:
- Pipe fittings (elbows, tees, couplings)
- Washers, O-rings, and seals
- Electrical tape, wire nuts, wire connectors
- Fuses and circuit breakers
- Light switches and outlets
- PVC pipe and glue
- Plumber's tape and sealant

SUPPLIERS:
- Hardware stores (small quantities)
- Wholesale plumbing/electrical suppliers (better prices)
- Online: bulk orders for common parts
- Build relationships with 2-3 suppliers

TRAINING RESOURCES:
- YouTube: "plumbing repair basics" and "electrical repair basics"
- Apprenticeship with an experienced tradesperson (best learning)
- Local trade schools and community colleges
- Online courses on plumbing/electrical basics

PERMITS AND LICENSES:
- Plumber's license (some areas require this)
- Electrician's license (most areas require this)
- Business registration
- Insurance (essential for electrical work)
- Safety certifications (recommended)''',
        'icon': 'plumbing',
    },
    {
        'title': 'Car Wash & Auto Detailing',
        'description': 'Start washing cars in your neighborhood - then build a proper car wash with premium services.',
        'long_description': '''Car ownership is growing globally. Every car needs regular washing. A car wash has low overhead, consistent demand, and excellent cash flow. You can start with a bucket and soap.

Step 1 - Your Comfort Zone: Offer to wash cars in your neighborhood. Set up with buckets, soap, and a sponge near a busy road or parking area. Wash cars manually. Charge affordable prices.

Step 2 - Grow: Invest in a pressure washer. Add interior cleaning as a premium service. Create a membership card for regular customers. Find a spot with access to water and drainage.

Step 3 - Creative Expansion: Offer premium detailing (polish, ceramic coating, interior deep clean). Create monthly wash packages for offices and estates. Partner with car dealerships for new car detailing. Add a waiting area with WiFi for customers. Offer pickup and drop-off service.

Cars will always need washing. The question is not IF they'll come - it's WHERE they'll go. Make it your place.''',
        'industry': 'services',
        'market_demand': 89,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 8000,
        'profit_range_max': 35000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 4000,
        'startup_cost_min': 200,
        'startup_cost_max': 2000,
        'time_to_revenue': 0,
        'time_to_profit': 2,
        'growth_potential': 68,
        'why_now': 'Car ownership is increasing in developing countries. Premium auto care is a growing trend. Water-efficient systems reduce operating costs.',
        'steps_to_start': 'Buy buckets, soap, and sponge\nFind a spot near a busy road or parking\nWash cars manually for neighbors\nAdd interior cleaning as premium\nGet a pressure washer as you grow\nCreate membership cards for regulars',
        'key_metrics': 'How many cars you wash per day\nHow much each car earns you\nHow many customers come back\nHow many join your membership',
        'strategies': '''Start with a bucket - no equipment needed
Be fast (15 min for basic wash)
Offer membership cards for regulars
Add premium services gradually
Keep prices visible and transparent
Partner with parking lots and dealerships''',
        'getting_started_guide': '''WEEK 1: Buy basic supplies: buckets, car wash soap, sponge, microfiber cloths, and a drying towel ($30-50). Find a spot near a busy road or parking area with water access.

WEEK 2: Start washing cars. Offer neighbors and passersby a basic wash for $3-5. Be fast (15-20 minutes per car) and thorough.

WEEK 3-4: Add interior cleaning as a premium service (+$3-5). Take before/after photos. Ask satisfied customers to tell their friends.

KEY ACTIONS:
- Find a spot with water access and drainage
- Price based on what other car washes charge in your area
- Be fast — time is money in this business
- Always use quality soap (cheap soap damages paint)
- Keep your area clean — dirty surroundings scare customers''',
        'market_guide': '''WHO BUYS:
- Car owners who want convenient, affordable washing
- Office workers who park nearby
- Families with multiple cars
- Taxi and ride-hailing drivers (regular washes)
- Car dealerships (new car detailing)

WHAT THEY PAY:
- Basic exterior wash: $3-5
- Wash + interior: $5-10
- Full detail (wash, polish, interior): $15-30
- Ceramic coating (premium): $50-100
- Monthly membership: $20-40

WHERE TO FIND THEM:
- Near busy roads and parking areas
- Residential estates and apartment complexes
- Office areas (lunchtime and after work)
- Car dealerships (partner for detailing)
- Social media (WhatsApp, Facebook groups)

REVENUE STREAMS:
- Basic washes (high volume, low price)
- Premium services (detailing, polish — high margin)
- Membership packages (predictable monthly income)
- Corporate contracts (office parking lots)
- Car dealership partnerships (new car prep)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CUSTOMERS:
1. Set up at a busy spot. Wash the first 2-3 cars at a discount.
2. Be fast and thorough — word spreads fast.
3. Post before/after photos on WhatsApp.
4. Offer a "first wash 20% off" deal.
5. Ask every customer to tell 1 friend.

KEEPING CUSTOMERS COMING BACK:
- Always deliver the same quality
- Be fast — don't make customers wait long
- Offer membership cards (10th wash free)
- Remember regulars' cars and preferences
- Send a WhatsApp reminder when they're due for a wash

LOW-COST MARKETING:
- WhatsApp status: post car wash photos daily
- Referral: "Bring a friend, you both get 10% off"
- Simple sign/banner at your wash spot
- Partner with parking lot managers
- Offer free washes to local taxi drivers (they tell everyone)''',
        'growth_guide': '''SCALING FROM BUCKET TO FULL CAR WASH:

Step 1 — Get a Pressure Washer ($100-300):
This speeds up washing 3x. You can wash more cars per hour and charge more for a better clean.

Step 2 — Add Premium Services:
Interior cleaning, polishing, and ceramic coating have much higher margins. A $50 ceramic coating takes 1 hour and earns more than 10 basic washes.

Step 3 — Membership Packages:
"Pay $30/month, wash unlimited." Memberships give you guaranteed income. Even if they don't come every week, you've already been paid.

Step 4 — Find a Permanent Spot:
Rent a small area with water access and drainage. A permanent spot brings walk-in customers and builds a brand.

Step 5 — Hire and Expand:
When you're fully booked, hire 1-2 helpers. Train them on your quality standards. You become the manager.

MINDSET: Car wash is a volume and consistency business. The more cars you wash, the more you earn. Focus on speed, quality, and building a loyal customer base. Repeat customers are everything.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Buckets, soap, sponge ($20-30)
- Microfiber cloths and drying towel ($10-20)
- Pressure washer ($100-300) — when you grow
- Vacuum cleaner for interiors ($50-100)
- Wax and polish products ($20-50)
- Signage for your wash spot ($20-50)

CLEANING PRODUCTS:
- Car wash soap (buy in bulk, 50% cheaper)
- Wax and polish (premium add-on)
- Interior cleaner and dashboard polish
- Tire shine (makes cars look new)
- Glass cleaner

SPACE REQUIREMENTS:
- Access to water (tap or tank)
- Drainage (for wastewater)
- Shade (car owners prefer not to wait in sun)
- Space for 2-3 cars at a time
- Parking for waiting customers

PERMITS AND LICENSES:
- Business registration (check local requirements)
- Water usage permit (some areas require this)
- Environmental permit (for wastewater disposal)
- Signage permit (for your shop sign)

TRAINING RESOURCES:
- YouTube: "car wash business setup"
- YouTube: "auto detailing for beginners"
- Online: "How to Start a Car Wash Business" guides
- Visit existing car washes and observe their process''',
        'icon': 'local_car_wash',
    },
    {
        'title': 'Mini Importation & E-commerce',
        'description': 'Start selling trending products on social media - then build a full e-commerce brand.',
        'long_description': '''The internet made global trade accessible to everyone. You can order products from China, India, or anywhere and sell in your local market. Start with $100-500 of inventory. No shop needed.

Step 1 - Your Comfort Zone: Research trending products on Instagram and TikTok. Order samples from Alibaba or 1688. Start selling on Instagram, Facebook Marketplace, or WhatsApp. Test what sells before investing heavily.

Step 2 - Grow: Reinvest profits into more stock. Build a brand name and logo. Create a simple website. Offer delivery and easy returns.

Step 3 - Creative Expansion: Create product bundles (starter packs, gift sets). Run flash sales and limited-time offers. Partner with influencers for product reviews. Start a "product of the week" subscription. Eventually, open a physical shop or warehouse.

Cross-border e-commerce is the great equalizer. Anyone with a phone and internet can compete with big retailers.''',
        'industry': 'retail',
        'market_demand': 87,
        'ease_of_entry': 'medium',
        'risk_level': 'medium',
        'profit_range_min': 8000,
        'profit_range_max': 50000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 6000,
        'startup_cost_min': 100,
        'startup_cost_max': 2000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 80,
        'why_now': 'Cross-border e-commerce platforms (1688, Alibaba, Temu) make sourcing easy. Social media selling is booming. Low startup cost makes it accessible to anyone.',
        'steps_to_start': 'Research trending products on social media\nOrder samples ($50-100) to test demand\nStart selling on Instagram and WhatsApp\nReinvest profits into more stock\nBuild a brand name and logo\nCreate a simple website as you grow',
        'key_metrics': 'How much profit you make per product\nHow fast your stock sells out\nHow many repeat customers you have\nHow much you spend vs earn on ads',
        'strategies': '''Start with products you know and use
Buy in small batches to test demand
Use social media for free marketing
Offer delivery and easy returns
Build a brand, not just a shop
Create product bundles for higher value''',
        'getting_started_guide': '''WEEK 1: Research trending products on Instagram, TikTok, and Facebook Marketplace. Look for products with high engagement and comments. Note what's selling well.

WEEK 2: Order samples from Alibaba, 1688, or Temu ($50-100). Test quality, shipping time, and packaging. Compare 2-3 suppliers.

WEEK 3-4: Start selling on Instagram and WhatsApp. Post product photos with clear prices. Offer delivery to build trust.

KEY ACTIONS:
- Research before buying (don't guess what sells)
- Order samples first (never buy bulk without testing)
- Price at 3-5x your cost (covers shipping, packaging, profit)
- Use social media for free marketing
- Track every expense and profit in a spreadsheet''',
        'market_guide': '''WHO BUYS:
- Young adults who shop on social media
- People looking for products not available locally
- Gift buyers looking for unique items
- Fashion-conscious individuals
- Tech gadget enthusiasts

WHAT THEY PAY:
- Phone accessories: $3-15
- Fashion items: $5-30
- Beauty products: $5-20
- Home gadgets: $5-25
- Gift items: $10-50

WHERE TO FIND THEM:
- Instagram (your shop page)
- Facebook Marketplace
- WhatsApp (direct sales)
- TikTok (product videos)
- Local markets (reselling to traders)

REVENUE STREAMS:
- Direct product sales (main income)
- Product bundles (higher value per order)
- Flash sales and limited offers (drive urgency)
- Subscription boxes (monthly product delivery)
- Wholesale to other sellers (bulk income)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CUSTOMERS:
1. Post product photos on Instagram with clear prices and delivery info.
2. Share on WhatsApp status: "New arrivals — DM to order."
3. Offer a "launch discount" — 10-20% off first orders.
4. Ask early customers to post reviews and tag you.
5. Run a small Instagram ad ($5-10) targeting your area.

KEEPING CUSTOMERS COMING BACK:
- Deliver on time (shipping delays kill trust)
- Package products nicely (first impression matters)
- Offer easy returns (reduces purchase risk)
- Send new arrival notifications on WhatsApp
- Create loyalty discounts (repeat buyer perks)

LOW-COST MARKETING:
- Instagram: post product photos and videos daily
- WhatsApp: status updates with new arrivals
- TikTok: short product demo videos
- Referral: "Refer a friend, you both get 10% off"
- Partner with micro-influencers (trade products for posts)''',
        'growth_guide': '''SCALING FROM DROPSHIPPING TO BRAND:

Step 1 — Reinvest Profits:
Put 50-70% of profits back into stock. Buy more of what sells. Drop what doesn't. Speed up your inventory turnover.

Step 2 — Build a Brand:
Create a brand name, logo, and packaging. Branded products sell 2-3x more than generic ones. People buy from brands they trust.

Step 3 — Create Product Bundles:
Bundle 3-5 products together at a slight discount. "Starter pack: $30 (worth $40 individually)." Bundles increase average order value.

Step 4 — Partner with Influencers:
Find micro-influencers (1000-10000 followers) in your niche. Send them free products in exchange for posts. This builds credibility.

Step 5 — Build a Website:
Once you have consistent sales, create a simple website. This makes you look professional and gives customers a place to browse and buy.

MINDSET: E-commerce is a numbers game. Test many products, double down on winners. Don't get attached to products that don't sell. Be fast, be responsive, and always deliver on time.''',
        'resources_guide': '''SOURCING PLATFORMS:
- Alibaba.com (wholesale from China)
- 1688.com (cheaper, Chinese interface)
- Temu (low prices, fast shipping)
- Amazon FBA (for US/EU markets)
- Local wholesale markets (for quick stock)

SHIPPING AND LOGISTICS:
- DHL, FedEx, UPS (fast, expensive)
- Sea freight (slow, cheapest for bulk)
- Local courier services (for delivery to customers)
- Freight forwarders (handle customs and clearance)

PACKAGING AND BRANDING:
- Custom packaging: boxes, bags, tissue paper ($50-100 for 100 pieces)
- Logo design: Canva (free) or Fiverr ($10-20)
- Brand stickers and labels ($20-50 for 100)
- Thank-you cards (builds customer loyalty)

SELLING PLATFORMS:
- Instagram Shop (free, visual)
- Facebook Marketplace (free, local reach)
- WhatsApp Business (free, direct sales)
- Jumia/Konga (local e-commerce platforms)
- Personal website (Shopify, WordPress — $10-30/month)

CUSTOMS AND IMPORTS:
- Check import duties for your country
- Some products require permits (cosmetics, electronics)
- Start with low-duty items (accessories, clothing)
- Keep receipts for all imports (for accounting)''',
        'icon': 'shopping_cart',
    },
    {
        'title': 'Graphic Design & Branding',
        'description': 'Start designing logos and social media posts - then build a full creative agency.',
        'long_description': '''Every business needs visual identity. Logo design, social media graphics, packaging - all in constant demand. You can learn design for free through YouTube. Tools like Canva and Figma make professional design accessible.

Step 1 - Your Comfort Zone: Learn Canva and Figma (free). Create 10 sample designs (logos, social media posts, flyers). Offer to design for friends' businesses at a low cost.

Step 2 - Grow: Build an Instagram portfolio showcasing your work. Create packages (logo + business card + social media kit). Get testimonials from satisfied clients.

Step 3 - Creative Expansion: Specialize in one industry (restaurants, salons, tech startups). Offer brand strategy consultations. Create design templates for sale. Build a retainer model (monthly design work for a fixed fee). Eventually, hire other designers and manage projects.

Design is thinking made visual. Every new business needs someone to make them look professional - that's you.''',
        'industry': 'creative',
        'market_demand': 86,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 8000,
        'profit_range_max': 40000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 0,
        'startup_cost_max': 500,
        'time_to_revenue': 0,
        'time_to_profit': 2,
        'growth_potential': 78,
        'why_now': 'Every new business needs branding. Social media created massive demand for visual content. AI tools speed up production but humans are still needed for strategy and creativity.',
        'steps_to_start': 'Learn Canva and Figma (free on YouTube)\nCreate 10 sample designs\nOffer discounted rates for first 5 clients\nCollect testimonials and case studies\nBuild an Instagram portfolio\nSpecialize in one industry',
        'key_metrics': 'How many projects you complete per month\nHow much each project earns\nHow many clients come back\nHow many refer their friends',
        'strategies': '''Start with Canva and Figma (free tools)
Specialize in one niche for expertise
Show before/after brand transformations
Offer brand packages, not just logos
Build recurring revenue through retainer contracts
Use social media as your portfolio''',
        'getting_started_guide': '''WEEK 1-2: Learn Canva (free) and Figma (free). Watch YouTube tutorials on logo design, social media graphics, and brand identity. Practice daily.

WEEK 3: Create 10 sample designs: logos, Instagram posts, flyers, business cards. These are your portfolio pieces — make them look professional.

WEEK 4: Offer to design for 3-5 friends' businesses at a discounted rate. Collect testimonials and build your portfolio.

KEY ACTIONS:
- Learn Canva first (easiest, most versatile)
- Study what successful brands look like (Apple, Nike, local brands)
- Create a consistent style that's uniquely yours
- Build a portfolio of 10-15 best pieces
- Set clear pricing for different design types''',
        'market_guide': '''WHO BUYS:
- New businesses needing logos and branding
- Restaurants and cafes needing menus and social media content
- Salons and beauty businesses needing flyers
- Tech startups needing professional identity
- Event organizers needing invitations and posters

WHAT THEY PAY:
- Logo design: $20-100
- Social media kit (10 posts): $30-80
- Business card design: $10-30
- Full brand package (logo + cards + social): $100-300
- Monthly retainer (ongoing design): $200-500

WHERE TO FIND THEM:
- Local business areas and markets
- Instagram (DM businesses with poor branding)
- Facebook business groups
- Fiverr and Upwork (online freelance)
- Referrals from past clients (best source)

REVENUE STREAMS:
- Logo and brand design (high margin, project-based)
- Social media content creation (recurring income)
- Print design (flyers, posters, menus)
- Monthly retainer contracts (predictable income)
- Design template sales (passive income)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Create 10 sample designs and post them on Instagram.
2. Offer discounted rates for your first 3-5 clients.
3. DM businesses on Instagram with poor branding: "I can improve your logo for $X."
4. Post in Facebook business groups offering design services.
5. Ask every client to refer 1 business owner.

KEEPING CLIENTS COMING BACK:
- Deliver on time (or earlier)
- Offer unlimited revisions for the first project
- Understand their business (design should solve a problem)
- Be proactive (suggest new ideas and improvements)
- Build long-term relationships, not one-off projects

LOW-COST MARKETING:
- Instagram: showcase your best work (this IS your portfolio)
- Behance and Dribbble (design communities)
- Referral: "Refer a business, get a free social media kit"
- Partner with web developers (they need designers)
- Offer free design tips on social media (builds authority)''',
        'growth_guide': '''SCALING FROM FREELANCER TO AGENCY:

Step 1 — Create Packages:
Standardize your services into clear packages. "Logo: $50. Brand package: $150. Monthly retainer: $300." Clear pricing makes selling easier.

Step 2 — Specialize in One Industry:
Choose one industry (restaurants, salons, startups). Become the expert designer for that niche. Specialization commands higher prices.

Step 3 — Build Recurring Revenue:
Offer monthly retainer contracts. "Pay $300/month, get 10 social media posts + 2 flyers." Retainers give you predictable income.

Step 4 — Hire Freelancers:
When demand exceeds your capacity, hire freelance designers. You manage the client and quality. They do the production work.

Step 5 — Offer Full Branding:
Expand beyond design to offer complete branding packages: logo + website + social media + business cards. One-stop shop for new businesses.

MINDSET: Design is a skill business. Your portfolio is your resume. Every project should be your best work. Quality over quantity. One amazing project brings 10 clients.''',
        'resources_guide': '''FREE TOOLS:
- Canva (graphic design, free tier)
- Figma (UI/UX design, free tier)
- GIMP (free Photoshop alternative)
- Unsplash (free stock photos)
- Google Fonts (free fonts)
- Coolors (color palette generator)

PAID TOOLS (when you grow):
- Adobe Creative Suite ($50/month) — industry standard
- Sketch ($100/year) — for Mac users
- Envato Elements ($16/month) — templates and assets

PORTFOLIO:
- Behance (free, professional portfolio)
- Dribbble (design community)
- Personal website (WordPress or Carrd, $10-20/month)
- Instagram (visual portfolio for social media design)

TRAINING RESOURCES:
- YouTube: "graphic design for beginners"
- Free courses: Canva Design School, Google UX Design
- Coursera: "Graphic Design Specialization"
- Local design meetups and workshops
- Design groups on Facebook and Discord

CLIENT MANAGEMENT:
- Trello or Asana (free project management)
- Google Workspace (free tier for email and docs)
- Zoom (free for client meetings)
- Simple contract template (protects both sides)''',
        'icon': 'palette',
    },
    {
        'title': 'Driving School',
        'description': 'Start teaching friends to drive - then build a professional driving school with multiple cars.',
        'long_description': '''Millions of people need to learn to drive every year. You don't need a dual-control car to start - teach in your own car first. The demand is constant and growing.

Step 1 - Your Comfort Zone: Teach friends and family members to drive. Help them practice for their driving test. Build confidence and develop your teaching style.

Step 2 - Grow: Get certified as a driving instructor. Get a dual-control car or install safety equipment. Set pricing per lesson and package. Advertise near schools and universities.

Step 3 - Creative Expansion: Offer "guaranteed pass" packages with free retakes. Create online theory courses for passive income. Partner with testing centers for referral commissions. Offer corporate fleet training for companies. Eventually, hire instructors and earn from their work.

Urbanization increases driving demand. Ride-hailing created new demand for licensed drivers. Everyone who can teach someone to drive has a business.''',
        'industry': 'education',
        'market_demand': 88,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 12000,
        'profit_range_max': 50000,
        'monthly_revenue_min': 1500,
        'monthly_revenue_max': 6000,
        'startup_cost_min': 3000,
        'startup_cost_max': 15000,
        'time_to_revenue': 1,
        'time_to_profit': 4,
        'growth_potential': 70,
        'why_now': 'Urbanization increases driving demand. Ride-hailing (Uber, Bolt) created new demand for licensed drivers. Online theory courses reduce overhead.',
        'steps_to_start': 'Teach friends and family first (build confidence)\nGet certified as a driving instructor\nGet a dual-control car or safety equipment\nSet pricing per lesson and package\nAdvertise near schools and universities\nOffer theory test preparation',
        'key_metrics': 'How many students you teach per month\nHow many pass their test\nHow much you earn per student\nHow many come from referrals',
        'strategies': '''Start teaching friends in your own car
Guarantee pass or free retake
Offer flexible scheduling (evenings, weekends)
Bundle lessons with license application help
Partner with corporate companies
Use online booking for convenience''',
        'getting_started_guide': '''WEEK 1-2: Teach 2-3 friends or family members to drive. Practice in a safe, empty parking lot. Help them prepare for their driving test.

WEEK 3-4: Get certified as a driving instructor (short course available in most areas). Learn the rules of the road and test requirements.

MONTH 2: Start advertising. Set pricing per lesson ($10-20) and package deals (10 lessons for $80-150). Find students through schools, churches, and social media.

KEY ACTIONS:
- Make sure your car is in good condition (reliable, insured)
- Learn the exact test requirements for your area
- Create a lesson plan for each session
- Be patient and encouraging — nervous students need calm teachers
- Set clear expectations: lesson duration, payment, cancellation policy''',
        'market_guide': '''WHO BUYS:
- Teenagers preparing for their first license
- Adults who never learned to drive
- People who failed their test and need refresher lessons
- New immigrants who need a local license
- Professionals needing license for work (Uber, delivery)

WHAT THEY PAY:
- Single lesson (1 hour): $10-20
- Package of 10 lessons: $80-150
- Intensive course (2 weeks): $200-400
- Test preparation package: $50-100
- Corporate fleet training: $100-200 per driver

WHERE TO FIND THEM:
- Schools and universities (young learners)
- Church and mosque communities
- Social media (Facebook groups, WhatsApp)
- Driving test centers (approach people waiting)
- Companies needing licensed drivers

REVENUE STREAMS:
- Individual lessons (main income)
- Package deals (higher upfront payment)
- Intensive courses (premium pricing)
- Online theory courses (passive income)
- Corporate training contracts (steady income)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 STUDENTS:
1. Teach 2-3 friends for free or cheap. Get testimonials.
2. Ask each student to refer 1 friend. Offer them a free lesson.
3. Post on WhatsApp: "Patient driving instructor — first lesson half price."
4. Visit schools and universities at term start.
5. Post in community Facebook groups.

KEEPING STUDENTS COMING BACK:
- Be patient and encouraging (never shout or criticize)
- Track each student's progress and share with them
- Offer extra sessions before their test
- Be flexible with scheduling (evenings, weekends)
- Handle complaints gracefully

LOW-COST MARKETING:
- WhatsApp status: share student success stories (with permission)
- Referral: "Refer a friend, you both get 1 free lesson"
- Simple flyers at schools and community centers
- Facebook posts: "Now accepting new students — [area]"
- Partner with test centers (they recommend instructors)''',
        'growth_guide': '''SCALING FROM SOLO INSTRUCTOR TO SCHOOL:

Step 1 — Build Your Student Base:
Aim for 5-10 students per week. That's $50-200/week from lessons alone. Focus on getting results — high pass rates bring more students.

Step 2 — Offer Package Deals:
Packages (10 lessons + test prep) give you upfront cash and lock in students. They also reduce no-shows.

Step 3 — Create Online Theory Content:
Record theory lessons and put them on YouTube or a simple website. This builds your reputation and can attract students from other areas.

Step 4 — Hire Instructors:
When demand exceeds your capacity, hire 1-2 other instructors. Pay them a commission (50-60% of lesson fees). You handle marketing and scheduling.

Step 5 — Open a Driving School:
Once you have 3+ instructors, brand yourself as a driving school. Get a proper office, branded car, and professional image.

MINDSET: Driving instruction is a trust business. Parents are entrusting their children to you. Students are trusting you with their safety. Be professional, patient, and reliable. Your reputation is everything.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Reliable car in good condition (essential)
- Dual-control car (recommended for safety, $1000-3000 to install)
- L-plates for the car ($5-10)
- Lesson plan materials ($10-20)
- Road map of your area ($10)
- Insurance for driving instruction ($200-500/year)

TRAINING AND CERTIFICATION:
- Driving instructor certification (required in most areas)
- First aid certificate (recommended)
- Defensive driving course (adds credibility)
- Online teaching courses (for theory lessons)

PERMITS AND LICENSES:
- Driving instructor license (essential)
- Business registration
- Insurance for instruction vehicle
- Check local requirements (varies by area)

TECHNOLOGY:
- WhatsApp Business (for student communication)
- Simple booking system (Google Calendar or app)
- Dashboard camera (for lesson recording, optional)
- Online platform for theory lessons (when you grow)

MARKETING MATERIALS:
- Business cards ($10 for 100)
- Simple flyers ($10 for 100)
- Social media pages (free)
- Student progress tracking sheets ($5 for print)
- Success rate statistics (builds trust)''',
        'icon': 'school',
    },
    {
        'title': 'Pet Grooming & Walking',
        'description': 'Start by walking dogs for neighbors - then build a full pet care business.',
        'long_description': '''The pet industry is worth over $300 billion globally and growing. Pet owners increasingly treat pets as family and spend generously on grooming and care. You don't need a shop to start - just love for animals.

Step 1 - Your Comfort Zone: Offer to walk dogs for neighbors. Charge per walk or per day. If you're good with grooming, offer basic baths and nail trims. Build trust through reliability and love for the animals.

Step 2 - Grow: Get basic grooming tools. Learn grooming through YouTube or short courses. Offer pickup and drop-off service. Build a client base in your neighborhood.

Step 3 - Creative Expansion: Create grooming packages (bath + trim + nail). Offer pet sitting for vacationing owners. Create a "pet of the month" social media feature. Partner with veterinary clinics for referrals. Eventually, open a mobile grooming van or a small grooming shop.

People love their pets. When you take care of their pets, you become part of their family.''',
        'industry': 'services',
        'market_demand': 83,
        'ease_of_entry': 'easy',
        'risk_level': 'low',
        'profit_range_min': 6000,
        'profit_range_max': 30000,
        'monthly_revenue_min': 800,
        'monthly_revenue_max': 3000,
        'startup_cost_min': 200,
        'startup_cost_max': 2000,
        'time_to_revenue': 0,
        'time_to_profit': 2,
        'growth_potential': 82,
        'why_now': 'Pet ownership surged during the pandemic and stayed high. Pet humanization trend means owners spend more on premium services. Walking apps make it easier to find clients.',
        'steps_to_start': 'Offer to walk dogs for neighbors\nCharge per walk or per day\nLearn basic grooming from YouTube\nGet basic grooming tools ($200-500)\nPost before/after photos on social media\nBuild a client base in your neighborhood',
        'key_metrics': 'How many pets you groom or walk per week\nHow much each pet earns you\nHow many owners come back\nHow many refer their friends',
        'strategies': '''Start walking dogs - no equipment needed
Specialize in small/medium dogs (easier, faster)
Offer pickup and drop-off service
Create grooming packages (bath + trim + nail)
Build trust through pet-safe practices
Partner with veterinary clinics for referrals''',
        'getting_started_guide': '''WEEK 1-2: Offer to walk dogs for 3-5 neighbors. Charge per walk ($3-5) or per day ($10-15). Build trust through reliability and love for animals.

WEEK 3-4: Learn basic grooming from YouTube (bath, nail trim, ear cleaning). Buy basic grooming tools ($100-200). Offer grooming to your walking clients first.

MONTH 2: Set up a grooming area at home or offer mobile grooming (at the client's house). Post before/after photos on WhatsApp.

KEY ACTIONS:
- Start with walking — zero equipment needed
- Build trust with pet owners before handling their pets
- Learn pet body language (safety first)
- Buy basic grooming tools: clippers, brushes, nail trimmer
- Set clear pricing for each service''',
        'market_guide': '''WHO BUYS:
- Dog and cat owners who don't have time to groom
- Pet owners who want professional grooming
- Elderly pet owners who struggle with grooming
- Busy professionals who need dog walking
- People going on vacation (pet sitting)

WHAT THEY PAY:
- Dog walk (30-60 min): $3-8
- Dog bath and dry: $10-25
- Full grooming (bath + trim + nails): $20-50
- Pet sitting (per day): $15-30
- Nail trim only: $5-10

WHERE TO FIND THEM:
- Residential neighborhoods with pets
- Veterinary clinics (ask to leave flyers)
- Pet shops and pet supply stores
- Social media (Facebook pet groups, Instagram)
- Nextdoor and community apps

REVENUE STREAMS:
- Dog walking (steady daily income)
- Grooming services (higher margin)
- Pet sitting (premium, while owners travel)
- Pet products (shampoo, treats, toys — 50-100% markup)
- Mobile grooming (premium convenience)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Walk dogs for 3-5 neighbors for free or cheap.
2. Ask each owner to tell 1 friend. Offer them a free walk.
3. Post on WhatsApp: "Reliable dog walker/groomer — your pet will love me."
4. Visit veterinary clinics and ask to leave flyers.
5. Join local pet groups on Facebook and offer your services.

KEEPING CLIENTS COMING BACK:
- Always be on time (pets need regular walks)
- Send photos of their pet during walks/grooming
- Remember each pet's name and preferences
- Handle emergencies calmly (call vet if needed)
- Be genuinely affectionate with the animals

LOW-COST MARKETING:
- WhatsApp status: post happy pet photos (with owner permission)
- Instagram: cute pet before/after grooming photos
- Referral: "Refer a pet owner, get a free walk"
- Partner with vet clinics (they recommend you)
- Sponsor local pet events''',
        'growth_guide': '''SCALING FROM WALKING TO PET BUSINESS:

Step 1 — Add Grooming ($10-50 per session):
Once you have walking clients, offer grooming. It's 3-5x the price of walking and takes similar time.

Step 2 — Mobile Grooming:
Offer to groom at the client's home. Charge a premium for convenience. You need a portable grooming kit ($200-500).

Step 3 — Pet Sitting:
Offer overnight pet sitting when owners travel. $15-30/night is easy money if you love animals.

Step 4 — Build a Team:
Hire 1-2 other animal lovers. They walk and groom while you manage scheduling and client relationships.

Step 5 — Open a Grooming Shop:
Once you have 20+ regular clients, consider a small grooming shop. But mobile grooming often earns more with lower overhead.

MINDSET: Pet business is about trust. Owners are giving you their family members. Be reliable, gentle, and genuinely caring. The pet's happiness is your best marketing tool.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Leash and collar ($10-20)
- Grooming clippers ($50-150)
- Brushes and combs ($20-40)
- Nail trimmer ($10-20)
- Pet shampoo ($10-20)
- Towels and grooming table ($30-50)

PET PRODUCTS TO SELL:
- Pet shampoo and conditioner
- Treats and chews
- Toys and accessories
- Leashes and collars
- Buy from wholesale pet suppliers (50-100% markup)

SPACE REQUIREMENTS:
- Home grooming area (spare room or garage)
- Or mobile setup (grooming in client's home)
- Outdoor space for dog walking
- Storage for supplies and products

PERMITS AND LICENSES:
- Business registration (check local requirements)
- Pet care business license (some areas require this)
- Insurance (covers pet injury or escape)
- No special permits needed for dog walking in most areas

TRAINING RESOURCES:
- YouTube: "dog grooming for beginners"
- YouTube: "dog walking safety tips"
- Online: Pet grooming courses (Penn Foster, Animal Behavior College)
- Local pet groomer apprenticeship (best learning)
- Pet first aid course (highly recommended)''',
        'icon': 'pets',
    },
    {
        'title': 'Photography & Videography',
        'description': 'Start taking photos for friends - then build a professional photography business serving events and brands.',
        'long_description': '''Every wedding, birthday, graduation, and business needs photography. You can start with a decent phone camera. The key is building a portfolio and reputation.

Step 1 - Your Comfort Zone: Take photos for friends' events for free or cheap. Practice portrait photography. Build a portfolio on Instagram. Focus on quality over quantity.

Step 2 - Grow: Invest in a proper camera. Specialize in one type (events, portraits, products). Create package deals for events. Partner with event planners for referrals.

Step 3 - Creative Expansion: Offer content creation packages for businesses. Create preset filters and sell them online. Teach photography workshops. Build a brand around your style. Eventually, hire second shooters and manage a team.

Social media created endless demand for visual content. If you can capture moments people want to remember, you have a business.''',
        'industry': 'creative',
        'market_demand': 85,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 8000,
        'profit_range_max': 50000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 5000,
        'startup_cost_min': 500,
        'startup_cost_max': 3000,
        'time_to_revenue': 1,
        'time_to_profit': 3,
        'growth_potential': 80,
        'why_now': 'Social media created massive demand for visual content. Businesses need professional photos for marketing. Content creation is a booming industry worldwide.',
        'steps_to_start': 'Take photos for friends (free or cheap)\nBuild a portfolio on Instagram\nSpecialize in one type (events, portraits)\nGet a proper camera once confident\nCreate package deals for events\nPartner with event planners',
        'key_metrics': 'How many shoots you do per month\nHow much each shoot earns\nHow many clients come back\nHow many follow you on social media',
        'strategies': '''Start with your phone - no camera needed
Specialize in one niche for expertise
Deliver edited photos within 48 hours
Build a referral program
Offer content creation packages for businesses
Use social media to showcase your work''',
        'getting_started_guide': '''WEEK 1-2: Take photos for friends' events for free or cheap. Practice portrait photography. Use your phone camera — modern phones take excellent photos.

WEEK 3: Build a portfolio on Instagram. Post your 10 best photos. Focus on one type: events, portraits, or products.

WEEK 4: Offer discounted rates for your first 3-5 paying clients. Collect testimonials. Ask every client to tag you on social media.

KEY ACTIONS:
- Start with your phone — no camera needed initially
- Study photography composition (rule of thirds, lighting)
- Practice daily — take photos of everything
- Learn basic editing (Snapseed, Lightroom Mobile — free)
- Set clear pricing for different session types''',
        'market_guide': '''WHO BUYS:
- Families wanting portraits and family photos
- Couples needing engagement/wedding photos
- Businesses needing product and brand photos
- Event organizers (birthdays, graduations, parties)
- Social media influencers needing content

WHAT THEY PAY:
- Portrait session (1 hour): $20-50
- Event coverage (2-3 hours): $50-150
- Wedding photography (full day): $200-800
- Product photos (per item): $5-15
- Social media content package: $50-200

WHERE TO FIND THEM:
- Social media (Instagram, Facebook)
- Wedding and event venues
- Church and mosque communities
- Business networks and chambers of commerce
- Referrals from past clients (best source)

REVENUE STREAMS:
- Portrait and family photography
- Event coverage (birthdays, weddings, parties)
- Product photography for e-commerce
- Social media content creation
- Photography workshops (teach others)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CLIENTS:
1. Photograph 2-3 friends' events for free. Get stunning results.
2. Post your best photos on Instagram with your contact info.
3. Offer a "first shoot 30% off" deal.
4. Ask every client to tag you and share your work.
5. Partner with event planners who need photographers.

KEEPING CLIENTS COMING BACK:
- Deliver edited photos within 48 hours (fast turnaround)
- Always over-deliver (more photos than promised)
- Be professional and punctual
- Remember each client's style and preferences
- Send a thank-you message after every shoot

LOW-COST MARKETING:
- Instagram: your portfolio IS your marketing
- Facebook: share photos in community groups
- Referral: "Refer a friend, get a free mini shoot"
- Partner with event planners and venues
- Offer free shoots to build portfolio (first 5 clients)''',
        'growth_guide': '''SCALING FROM PHONE TO PROFESSIONAL:

Step 1 — Invest in a Camera ($300-800):
Once you have paying clients, a proper camera elevates your work. Start with a mirrorless or DSLR camera. Your phone got you started, a camera takes you further.

Step 2 — Specialize:
Choose one type: weddings, portraits, products, or events. Specialization builds expertise and reputation. Charge premium prices for your niche.

Step 3 — Create Packages:
Bundle services: "Basic: 1-hour shoot, 20 edited photos. Premium: 3-hour shoot, 50 edited photos + album." Packages increase average order value.

Step 4 — Add Video:
Offer video services alongside photography. Wedding videography, event highlights, and social media videos have huge demand.

Step 5 — Build a Team:
Hire second shooters for large events. Train them on your style. You become the lead photographer and creative director.

MINDSET: Photography is an art and a business. Your creative eye attracts clients, but your professionalism keeps them. Be reliable, be fast, and always deliver more than expected.''',
        'resources_guide': '''EQUIPMENT NEEDED:
- Phone camera (start here, free)
- DSLR or mirrorless camera ($300-800) — when you grow
- Basic lens kit (18-55mm, $100-200)
- Tripod ($30-50)
- External flash ($50-100)
- Memory cards and extra batteries ($30-50)

EDITING SOFTWARE:
- Snapseed (free, mobile editing)
- Lightroom Mobile (free tier)
- GIMP (free Photoshop alternative)
- Canva (for social media graphics)
- Adobe Lightroom ($10/month) — when you grow

PORTFOLIO:
- Instagram (visual portfolio, free)
- Personal website (Squarespace, $12/month)
- Google My Business (free, for local clients)
- Behance (professional photography community)

TRAINING RESOURCES:
- YouTube: "photography for beginners"
- YouTube: "photo editing tutorial"
- Free courses: Coursera "Photography Basics"
- Local photography workshops and meetups
- Photography groups on Facebook

BUSINESS TOOLS:
- WhatsApp Business (for client communication)
- Google Calendar (for scheduling)
- Simple contract template (protects both sides)
- Invoice generator (free online tools)''',
        'icon': 'photo_camera',
    },
    {
        'title': 'Mini Supermarket / Provision Store',
        'description': 'Start selling everyday items from a small space - then grow into a fully stocked neighborhood store.',
        'long_description': '''The corner store is the backbone of commerce in every country. People need everyday items close to home. You don't need a big shop to start - a small table or stall works.

Step 1 - Your Comfort Zone: Start with the top 20 everyday items (bread, eggs, milk, sachets of water, snacks, phone cards). Sell from a small table or spare room in your house. Know your customers by name.

Step 2 - Grow: Rent a small shop in a residential area. Stock the top 50 everyday items. Add a freezer for cold drinks and ice cream. Set up a simple inventory system.

Step 3 - Creative Expansion: Offer home delivery for regular customers. Create a "daily essentials" package for families. Add a charging station for phones. Offer credit to trusted regulars (carefully). Partner with suppliers for better bulk pricing. Eventually, open a second location.

People always need everyday items. Be the store that's close, reliable, and knows their name.''',
        'industry': 'retail',
        'market_demand': 93,
        'ease_of_entry': 'medium',
        'risk_level': 'low',
        'profit_range_min': 6000,
        'profit_range_max': 24000,
        'monthly_revenue_min': 1000,
        'monthly_revenue_max': 4000,
        'startup_cost_min': 1000,
        'startup_cost_max': 8000,
        'time_to_revenue': 0,
        'time_to_profit': 3,
        'growth_potential': 60,
        'why_now': 'People still prefer buying daily necessities from nearby stores. Neighborhood retail is stable even during economic downturns. Low risk, steady income.',
        'steps_to_start': 'Start with top 20 everyday items\nSell from a table or spare room\nKnow your customers by name\nRent a small shop once selling daily\nStock the top 50 items\nAdd a freezer for cold drinks',
        'key_metrics': 'How much you sell daily\nWhich items sell fastest\nHow many customers come back\nHow much profit you make per item',
        'strategies': '''Start with a table - no shop needed
Keep the most popular items always in stock
Know your customers by name
Stay open early morning to late evening
Track every item with a simple ledger
Offer home delivery for regular customers''',
        'getting_started_guide': '''WEEK 1: Start with the top 20 everyday items (bread, eggs, milk, sachet water, snacks, phone cards, soap, rice, beans, oil). Buy from a wholesale market. Set up a small table or spare room.

WEEK 2-3: Start selling. Know your customers by name. Track every sale in a notebook. Be open early morning to late evening.

WEEK 4: Once you have daily customers, rent a small shop in a residential area. Stock the top 50 everyday items. Add a freezer for cold drinks.

KEY ACTIONS:
- Start with a table — no shop needed
- Buy from wholesale markets (cheapest prices)
- Price each item to make at least 20-30% profit
- Keep a simple sales notebook (item, quantity, price, profit)
- Know your customers by name — that's your advantage over supermarkets''',
        'market_guide': '''WHO BUYS:
- Households needing daily essentials
- Workers buying lunch and snacks
- Students needing quick items
- Parents buying for children
- Neighbors who prefer convenience over distance

WHAT THEY PAY:
- Sachet water: $0.10-0.20
- Bread: $0.50-1.50
- Eggs (per crate): $3-5
- Rice (per kg): $1-3
- Snacks: $0.20-1.00
- Phone cards: $1-5

WHERE TO FIND THEM:
- Residential areas (near homes)
- Schools and universities
- Office areas (lunchtime sales)
- Bus stops and market areas
- Church and mosque communities

REVENUE STREAMS:
- Daily essentials (main income, high volume)
- Snacks and drinks (higher margin)
- Phone credit and data sales
- Home delivery for regular customers
- Bulk sales to nearby shops (wholesale income)''',
        'marketing_guide': '''GETTING YOUR FIRST 10 CUSTOMERS:
1. Set up your table or shop. Stock the most needed items.
2. Greet everyone who passes by. Be friendly and helpful.
3. Offer a "welcome discount" for first-time buyers.
4. Know each customer's name and what they usually buy.
5. Stay open consistent hours — people need to know when to find you.

KEEPING CUSTOMERS COMING BACK:
- Know your customers by name
- Always have the items they need in stock
- Be open early morning to late evening
- Offer credit to trusted regulars (carefully)
- Deliver to homes for regular customers

LOW-COST MARKETING:
- Word of mouth (best marketing for local stores)
- WhatsApp status: post new arrivals and specials
- Simple signboard outside your shop
- Offer "bring a friend" discounts
- Sponsor local events (builds community goodwill)''',
        'growth_guide': '''SCALING FROM TABLE TO STORE:

Step 1 — Rent a Small Shop ($50-200/month):
Once daily sales exceed your table capacity, move to a proper shop. Choose a residential area with foot traffic.

Step 2 — Stock the Top 50 Items:
Expand from 20 to 50 everyday items. Add a freezer for cold drinks and ice cream. These have high margins and steady demand.

Step 3 — Add Services:
Offer phone charging ($0.50-1), photocopying ($0.10-0.50 per page), and bill payments. These services bring people into your shop who also buy items.

Step 4 — Home Delivery:
Offer delivery for regular customers. A quick WhatsApp message and someone delivers. This builds loyalty and increases sales.

Step 5 — Open a Second Location:
Once your first shop is profitable and running well, open a second one in a different area. Hire a manager for the first shop.

MINDSET: Provision store is a relationship business. Your customers are your neighbors. Know them, serve them well, and they'll choose you over the supermarket every time. Convenience and trust win over price.''',
        'resources_guide': '''STOCK SOURCES:
- Wholesale markets (cheapest for bulk)
- Direct from distributors (better prices for regular orders)
- Online wholesale platforms (Jumia, Konga)
- Build relationships with 3-5 suppliers
- Compare prices from 2-3 suppliers before committing

EQUIPMENT NEEDED:
- Shelving and display racks ($50-200)
- Counter/table ($20-50)
- Cash box or simple POS ($20-50)
- Freezer for cold drinks ($100-300)
- Weighing scale ($20-50)
- Signboard ($20-50)

STOCK MANAGEMENT:
- Track every item in a notebook or spreadsheet
- Count stock weekly (know what's selling and what's not)
- Reorder popular items before they run out
- Remove items that don't sell after 2 weeks
- Buy in bulk for items you sell daily

PERMITS AND LICENSES:
- Business registration (check local requirements)
- Shop license for commercial space
- Health permit (if selling food items)
- Tax registration (if earning above threshold)

BUSINESS TOOLS:
- WhatsApp Business (free, for customer communication)
- Simple cash book (track daily sales and expenses)
- Calculator (for quick change)
- Price tags on all items (builds trust)
- Receipt book (for larger purchases)''',
        'icon': 'store',
    },
]

for data in ideas:
    Idea.objects.create(**data)

print(f'Seeded {Idea.objects.count()} worldwide business ideas with growth guides')
