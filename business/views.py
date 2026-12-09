from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from payments.decorators import subscription_required
from connections.models import PlatformConnection
from connections.services import seed_connection_messages
from .models import Task, Contact, BusinessNote, BusinessListing, BusinessConnection


@login_required
def hub_view(request):
    tasks = Task.objects.filter(user=request.user)
    contacts = Contact.objects.filter(user=request.user)
    notes = BusinessNote.objects.filter(user=request.user)

    if request.method == 'POST':
        section = request.POST.get('section', '')

        if section == 'add_task':
            title = request.POST.get('title', '').strip()
            if title:
                due_raw = request.POST.get('due_date', '').strip()
                due_date = None
                if due_raw:
                    try:
                        due_date = timezone.datetime.strptime(due_raw, '%Y-%m-%d').date()
                    except ValueError:
                        due_date = None
                Task.objects.create(
                    user=request.user,
                    title=title,
                    description=request.POST.get('description', ''),
                    priority=request.POST.get('priority', 'medium'),
                    due_date=due_date,
                )
                messages.success(request, 'Task added!')
            return redirect('business_hub')

        elif section == 'toggle_task':
            task_id = request.POST.get('task_id')
            task = get_object_or_404(Task, id=task_id, user=request.user)
            task.completed = not task.completed
            task.status = 'done' if task.completed else 'pending'
            task.save()
            return redirect('business_hub')

        elif section == 'delete_task':
            task_id = request.POST.get('task_id')
            Task.objects.filter(id=task_id, user=request.user).delete()
            return redirect('business_hub')

        elif section == 'add_contact':
            name = request.POST.get('name', '').strip()
            if name:
                Contact.objects.create(
                    user=request.user,
                    name=name,
                    phone=request.POST.get('phone', ''),
                    email=request.POST.get('email', ''),
                    company=request.POST.get('company', ''),
                    notes=request.POST.get('notes', ''),
                )
                messages.success(request, 'Contact saved!')
            return redirect('business_hub')

        elif section == 'delete_contact':
            contact_id = request.POST.get('contact_id')
            Contact.objects.filter(id=contact_id, user=request.user).delete()
            return redirect('business_hub')

        elif section == 'add_note':
            title = request.POST.get('title', '').strip()
            if title:
                BusinessNote.objects.create(
                    user=request.user,
                    title=title,
                    content=request.POST.get('content', ''),
                )
                messages.success(request, 'Note saved!')
            return redirect('business_hub')

        elif section == 'delete_note':
            note_id = request.POST.get('note_id')
            BusinessNote.objects.filter(id=note_id, user=request.user).delete()
            return redirect('business_hub')

    return render(request, 'business/hub.html', {
        'tasks': tasks,
        'contacts': contacts,
        'notes': notes,
        'today': timezone.now(),
    })


@login_required
def directory_view(request):
    query = request.GET.get('q', '').strip()
    industry = request.GET.get('industry', '').strip()

    listings = BusinessListing.objects.filter(is_published=True).select_related('user')

    if query:
        listings = listings.filter(
            Q(business_name__icontains=query) |
            Q(description__icontains=query) |
            Q(location__icontains=query)
        )
    if industry:
        listings = listings.filter(industry=industry)

    user_following_ids = BusinessConnection.objects.filter(
        follower=request.user
    ).values_list('following_id', flat=True)

    user_listing = BusinessListing.objects.filter(user=request.user).first()

    context = {
        'listings': listings,
        'user_following_ids': list(user_following_ids),
        'user_listing': user_listing,
        'search_query': query,
        'selected_industry': industry,
        'industries': [c for c in BusinessListing._meta.get_field('industry').choices if c[0] != 'other'],
    }
    return render(request, 'business/directory.html', context)


@login_required
def my_business_view(request):
    listing = BusinessListing.objects.filter(user=request.user).first()
    follower_count = 0
    following_count = 0
    if listing:
        follower_count = BusinessConnection.objects.filter(following=request.user).count()
        following_count = BusinessConnection.objects.filter(follower=request.user).count()

    if request.method == 'POST':
        action = request.POST.get('action', '')

        if action == 'save':
            business_name = request.POST.get('business_name', '').strip()
            if not business_name:
                messages.error(request, 'Business name is required.')
            else:
                ig = request.POST.get('instagram_handle', '').strip()
                wa = request.POST.get('whatsapp_number', '').strip()
                tt = request.POST.get('tiktok_handle', '').strip()
                email = request.POST.get('email', '').strip()

                if listing:
                    listing.business_name = business_name
                    listing.industry = request.POST.get('industry', 'other')
                    listing.description = request.POST.get('description', '')
                    listing.location = request.POST.get('location', '')
                    listing.website = request.POST.get('website', '')
                    listing.phone = request.POST.get('phone', '')
                    listing.email = email
                    listing.logo_url = request.POST.get('logo_url', '')
                    listing.instagram_handle = ig
                    listing.whatsapp_number = wa
                    listing.tiktok_handle = tt
                    listing.save()
                    messages.success(request, 'Business profile updated!')
                else:
                    listing = BusinessListing.objects.create(
                        user=request.user,
                        business_name=business_name,
                        industry=request.POST.get('industry', 'other'),
                        description=request.POST.get('description', ''),
                        location=request.POST.get('location', ''),
                        website=request.POST.get('website', ''),
                        phone=request.POST.get('phone', ''),
                        email=email,
                        logo_url=request.POST.get('logo_url', ''),
                        instagram_handle=ig,
                        whatsapp_number=wa,
                        tiktok_handle=tt,
                    )
                    messages.success(request, 'Business profile created! Share it with the community.')

                # Auto-link messaging platforms
                platform_handles = {
                    'instagram': (ig, ig),
                    'whatsapp': (wa, wa),
                    'tiktok': (tt, tt),
                    'email': (email, email),
                }
                for platform, (handle, account_id) in platform_handles.items():
                    if handle:
                        existing = PlatformConnection.objects.filter(
                            user=request.user, platform=platform
                        ).first()
                        if not existing:
                            conn = PlatformConnection.objects.create(
                                user=request.user,
                                platform=platform,
                                label=f"My Business {dict(PlatformConnection.PLATFORM_CHOICES).get(platform, platform)}",
                                account_name=handle,
                                account_id=account_id or handle,
                                is_active=True,
                            )
                            seeded = seed_connection_messages(conn)
                            if seeded:
                                messages.info(
                                    request,
                                    f'{len(seeded)} message{"s" if len(seeded) > 1 else ""} loaded from your {conn.get_platform_display()}.'
                                )
                return redirect('my_business')

        elif action == 'toggle_publish':
            if listing:
                listing.is_published = not listing.is_published
                listing.save()
                status = 'published' if listing.is_published else 'unpublished'
                messages.success(request, f'Business {status} in the community directory.')
            return redirect('my_business')

    industry_choices = BusinessListing._meta.get_field('industry').choices

    return render(request, 'business/my_business.html', {
        'listing': listing,
        'follower_count': follower_count,
        'following_count': following_count,
        'industry_choices': industry_choices,
    })


@login_required
def business_detail_view(request, listing_id):
    listing = get_object_or_404(BusinessListing, id=listing_id, is_published=True)
    is_own = listing.user == request.user
    is_following = BusinessConnection.objects.filter(
        follower=request.user, following=listing.user
    ).exists()
    follower_count = BusinessConnection.objects.filter(following=listing.user).count()

    other_listings = BusinessListing.objects.filter(
        is_published=True, industry=listing.industry
    ).exclude(id=listing.id).select_related('user')[:3]

    return render(request, 'business/detail.html', {
        'listing': listing,
        'is_own': is_own,
        'is_following': is_following,
        'follower_count': follower_count,
        'other_listings': other_listings,
    })


@login_required
def toggle_connect_view(request, user_id):
    if request.method != 'POST':
        return redirect('business_directory')

    target = get_object_or_404(User, id=user_id)
    if target == request.user:
        messages.warning(request, 'You cannot connect with yourself.')
        return redirect('business_directory')

    connection = BusinessConnection.objects.filter(
        follower=request.user, following=target
    ).first()

    if connection:
        connection.delete()
        messages.info(request, f'Disconnected from {target.username}.')
    else:
        BusinessConnection.objects.create(follower=request.user, following=target)
        messages.success(request, f'Connected with {target.username}!')

    return redirect('business_directory')
