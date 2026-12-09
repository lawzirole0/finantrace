from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Task, Contact, BusinessNote, BusinessListing, BusinessConnection


class TaskModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.user.profile.subscription_status = 'startup'
        self.user.profile.save(update_fields=['subscription_status'])

    def test_create_task(self):
        task = Task.objects.create(
            user=self.user,
            title="Test Task",
            priority="high",
            due_date="2026-08-01",
        )
        self.assertEqual(str(task), "Test Task")
        self.assertEqual(task.priority, "high")
        self.assertFalse(task.completed)


class ContactModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.user.profile.subscription_status = 'startup'
        self.user.profile.save(update_fields=['subscription_status'])

    def test_create_contact(self):
        contact = Contact.objects.create(
            user=self.user,
            name="John Doe",
            phone="+2348012345678",
            email="john@example.com",
        )
        self.assertEqual(str(contact), "John Doe")


class BusinessNoteModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.user.profile.subscription_status = 'startup'
        self.user.profile.save(update_fields=['subscription_status'])

    def test_create_note(self):
        note = BusinessNote.objects.create(
            user=self.user,
            title="Business Idea",
            content="Some notes here",
        )
        self.assertEqual(str(note), "Business Idea")


class HubViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="pass123")
        self.user.profile.subscription_status = 'startup'
        self.user.profile.save(update_fields=['subscription_status'])
        self.client.login(username='testuser', password='pass123')

    def test_hub_loads(self):
        response = self.client.get(reverse('business_hub'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'business/hub.html')

    def test_add_task(self):
        response = self.client.post(reverse('business_hub'), {
            'section': 'add_task',
            'title': 'New Task',
            'priority': 'high',
        })
        self.assertRedirects(response, reverse('business_hub'))
        self.assertTrue(Task.objects.filter(user=self.user, title='New Task').exists())

    def test_add_contact(self):
        response = self.client.post(reverse('business_hub'), {
            'section': 'add_contact',
            'name': 'Jane Doe',
            'phone': '+2348098765432',
        })
        self.assertRedirects(response, reverse('business_hub'))
        self.assertTrue(Contact.objects.filter(user=self.user, name='Jane Doe').exists())

    def test_add_note(self):
        response = self.client.post(reverse('business_hub'), {
            'section': 'add_note',
            'title': 'My Note',
            'content': 'Note content',
        })
        self.assertRedirects(response, reverse('business_hub'))
        self.assertTrue(BusinessNote.objects.filter(user=self.user, title='My Note').exists())

    def test_toggle_task(self):
        task = Task.objects.create(user=self.user, title="Toggle Me")
        response = self.client.post(reverse('business_hub'), {
            'section': 'toggle_task',
            'task_id': task.id,
        })
        self.assertRedirects(response, reverse('business_hub'))
        task.refresh_from_db()
        self.assertTrue(task.completed)

    def test_delete_task(self):
        task = Task.objects.create(user=self.user, title="Delete Me")
        response = self.client.post(reverse('business_hub'), {
            'section': 'delete_task',
            'task_id': task.id,
        })
        self.assertRedirects(response, reverse('business_hub'))
        self.assertFalse(Task.objects.filter(id=task.id).exists())

    def test_delete_contact(self):
        contact = Contact.objects.create(user=self.user, name="Delete Me")
        response = self.client.post(reverse('business_hub'), {
            'section': 'delete_contact',
            'contact_id': contact.id,
        })
        self.assertRedirects(response, reverse('business_hub'))
        self.assertFalse(Contact.objects.filter(id=contact.id).exists())

    def test_delete_note(self):
        note = BusinessNote.objects.create(user=self.user, title="Delete Me")
        response = self.client.post(reverse('business_hub'), {
            'section': 'delete_note',
            'note_id': note.id,
        })
        self.assertRedirects(response, reverse('business_hub'))
        self.assertFalse(BusinessNote.objects.filter(id=note.id).exists())


class BusinessListingModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="shopowner", password="pass123")

    def test_create_listing(self):
        listing = BusinessListing.objects.create(
            user=self.user,
            business_name="Chisom's Fashion Hub",
            industry="retail",
            location="Lagos, Nigeria",
        )
        self.assertEqual(str(listing), "Chisom's Fashion Hub")
        self.assertFalse(listing.is_published)

    def test_default_industry(self):
        listing = BusinessListing.objects.create(user=self.user, business_name="Test Biz")
        self.assertEqual(listing.industry, "other")

    def test_one_to_one_constraint(self):
        BusinessListing.objects.create(user=self.user, business_name="First")
        with self.assertRaises(Exception):
            BusinessListing.objects.create(user=self.user, business_name="Second")


class BusinessConnectionModelTest(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="pass123")
        self.bob = User.objects.create_user(username="bob", password="pass123")

    def test_create_connection(self):
        conn = BusinessConnection.objects.create(follower=self.alice, following=self.bob)
        self.assertEqual(str(conn), "alice → bob")

    def test_unique_together(self):
        BusinessConnection.objects.create(follower=self.alice, following=self.bob)
        with self.assertRaises(Exception):
            BusinessConnection.objects.create(follower=self.alice, following=self.bob)

    def test_reverse_relation(self):
        BusinessConnection.objects.create(follower=self.alice, following=self.bob)
        self.assertEqual(self.alice.following.count(), 1)
        self.assertEqual(self.bob.followers.count(), 1)


class BusinessNetworkViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="networker", password="pass123")
        self.client.login(username='networker', password='pass123')

        self.other = User.objects.create_user(username="otherbiz", password="pass123")
        self.listing = BusinessListing.objects.create(
            user=self.other,
            business_name="Test Business",
            industry="tech",
            location="Lagos",
            description="A test business",
            is_published=True,
        )

    def test_directory_get(self):
        response = self.client.get(reverse('business_directory'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'business/directory.html')
        self.assertIn('listings', response.context)

    def test_directory_shows_published_only(self):
        unpublished = BusinessListing.objects.create(
            user=User.objects.create_user(username="hidden", password="pass123"),
            business_name="Hidden Biz",
            is_published=False,
        )
        response = self.client.get(reverse('business_directory'))
        self.assertIn(self.listing, response.context['listings'])
        self.assertNotIn(unpublished, response.context['listings'])

    def test_directory_search(self):
        response = self.client.get(reverse('business_directory'), {'q': 'Test'})
        self.assertIn(self.listing, response.context['listings'])

    def test_directory_search_no_match(self):
        response = self.client.get(reverse('business_directory'), {'q': 'zzzzz'})
        self.assertEqual(list(response.context['listings']), [])

    def test_my_business_get(self):
        response = self.client.get(reverse('my_business'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'business/my_business.html')

    def test_my_business_create(self):
        response = self.client.post(reverse('my_business'), {
            'action': 'save',
            'business_name': 'My New Biz',
            'industry': 'food',
            'location': 'Abuja',
        })
        self.assertRedirects(response, reverse('my_business'))
        self.assertTrue(BusinessListing.objects.filter(user=self.user, business_name='My New Biz').exists())

    def test_my_business_update(self):
        listing = BusinessListing.objects.create(user=self.user, business_name="Original Name")
        response = self.client.post(reverse('my_business'), {
            'action': 'save',
            'business_name': 'Updated Name',
            'industry': 'tech',
        })
        self.assertRedirects(response, reverse('my_business'))
        listing.refresh_from_db()
        self.assertEqual(listing.business_name, 'Updated Name')

    def test_toggle_publish(self):
        listing = BusinessListing.objects.create(user=self.user, business_name="Toggle Me")
        self.assertFalse(listing.is_published)
        self.client.post(reverse('my_business'), {'action': 'toggle_publish'})
        listing.refresh_from_db()
        self.assertTrue(listing.is_published)

    def test_business_detail_get(self):
        response = self.client.get(reverse('business_detail', args=[self.listing.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'business/detail.html')

    def test_business_detail_404_for_unpublished(self):
        hidden_user = User.objects.create_user(username="hiddenuser", password="pass123")
        unpublished = BusinessListing.objects.create(
            user=hidden_user,
            business_name="Hidden Biz",
            is_published=False,
        )
        response = self.client.get(reverse('business_detail', args=[unpublished.id]))
        self.assertEqual(response.status_code, 404)

    def test_connect_with_user(self):
        response = self.client.post(reverse('toggle_connect', args=[self.other.id]))
        self.assertRedirects(response, reverse('business_directory'))
        self.assertTrue(BusinessConnection.objects.filter(follower=self.user, following=self.other).exists())

    def test_disconnect_user(self):
        BusinessConnection.objects.create(follower=self.user, following=self.other)
        response = self.client.post(reverse('toggle_connect', args=[self.other.id]))
        self.assertRedirects(response, reverse('business_directory'))
        self.assertFalse(BusinessConnection.objects.filter(follower=self.user, following=self.other).exists())

    def test_cannot_connect_with_self(self):
        response = self.client.post(reverse('toggle_connect', args=[self.user.id]))
        self.assertRedirects(response, reverse('business_directory'))
        self.assertFalse(BusinessConnection.objects.filter(follower=self.user, following=self.user).exists())
