from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Conversation, Message


class ConversationModelTest(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user(username='alice', password='pass12345')
        self.u2 = User.objects.create_user(username='bob', password='pass12345')

    def test_get_or_create_for_sorts_by_id(self):
        conv = Conversation.get_or_create_for(self.u2, self.u1)
        a, b = sorted([self.u1, self.u2], key=lambda u: u.id)
        self.assertEqual(conv.user1, a)
        self.assertEqual(conv.user2, b)
        self.assertEqual(conv.other_user(self.u1), self.u2)

    def test_get_or_create_returns_same_conversation(self):
        c1 = Conversation.get_or_create_for(self.u1, self.u2)
        c2 = Conversation.get_or_create_for(self.u2, self.u1)
        self.assertEqual(c1.id, c2.id)
        self.assertEqual(Conversation.objects.count(), 1)

    def test_other_user(self):
        conv = Conversation.get_or_create_for(self.u1, self.u2)
        self.assertEqual(conv.other_user(self.u1), self.u2)
        self.assertEqual(conv.other_user(self.u2), self.u1)


class ChatViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='alice', password='pass12345')
        self.other = User.objects.create_user(username='bob', password='pass12345')
        self.user.profile.phone = '08012345678'
        self.user.profile.save()
        self.client.login(username='alice', password='pass12345')

    def _chat(self):
        conv = Conversation.get_or_create_for(self.user, self.other)
        Message.objects.create(conversation=conv, sender=self.other, body='Hello there')
        Message.objects.create(conversation=conv, sender=self.user, body='Hi Bob')
        return conv

    def test_chat_list_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('chat_list'))
        self.assertEqual(response.status_code, 302)

    def test_chat_list_empty_state(self):
        response = self.client.get(reverse('chat_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'chat/list.html')
        self.assertContains(response, 'No chats yet')

    def test_chat_list_renders_conversations(self):
        self._chat()
        response = self.client.get(reverse('chat_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'bob')
        self.assertContains(response, 'Hi Bob')

    def test_chat_list_counts_unread(self):
        self._chat()
        response = self.client.get(reverse('chat_list'))
        self.assertContains(response, '>1 new<')

    def test_chat_room_get_creates_conversation(self):
        response = self.client.get(reverse('chat_room', kwargs={'user_id': self.other.id}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'chat/room.html')
        self.assertTrue(Conversation.objects.filter(user1=self.user, user2=self.other).exists())

    def test_chat_room_shows_other_contact(self):
        response = self.client.get(reverse('chat_room', kwargs={'user_id': self.other.id}))
        self.assertContains(response, 'bob')

    def test_chat_room_post_creates_message(self):
        response = self.client.post(reverse('chat_room', kwargs={'user_id': self.other.id}), {
            'body': 'Are you free today?',
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('chat_room', kwargs={'user_id': self.other.id}))
        conv = Conversation.objects.get(user1=self.user, user2=self.other)
        msg = conv.messages.get(sender=self.user)
        self.assertEqual(msg.body, 'Are you free today?')
        self.assertFalse(msg.is_read)

    def test_chat_room_post_ignores_blank(self):
        response = self.client.post(reverse('chat_room', kwargs={'user_id': self.other.id}), {
            'body': '   ',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Message.objects.count(), 0)

    def test_chat_room_rejects_too_long_message(self):
        response = self.client.post(reverse('chat_room', kwargs={'user_id': self.other.id}), {
            'body': 'x' * 2001,
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('chat_room', kwargs={'user_id': self.other.id}))
        self.assertEqual(Message.objects.count(), 0)

    def test_chat_room_accepts_max_length_message(self):
        response = self.client.post(reverse('chat_room', kwargs={'user_id': self.other.id}), {
            'body': 'x' * 2000,
        })
        self.assertEqual(response.status_code, 302)
        conv = Conversation.objects.get(user1=self.user, user2=self.other)
        self.assertEqual(conv.messages.get(sender=self.user).body, 'x' * 2000)

    def test_chat_room_marks_incoming_read(self):
        conv = self._chat()
        self.client.login(username='alice', password='pass12345')
        response = self.client.get(reverse('chat_room', kwargs={'user_id': self.other.id}))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(conv.messages.filter(sender=self.other, is_read=False).exists())
        self.assertTrue(conv.messages.filter(sender=self.user, is_read=False).exists())

    def test_chat_room_other_side_sees_unread(self):
        self._chat()
        self.client.login(username='bob', password='pass12345')
        response = self.client.get(reverse('chat_list'))
        self.assertContains(response, '>1 new<')

    def test_chat_room_404_for_unknown_user(self):
        response = self.client.get(reverse('chat_room', kwargs={'user_id': 9999}))
        self.assertEqual(response.status_code, 404)

    def test_cannot_message_self(self):
        response = self.client.post(reverse('chat_room', kwargs={'user_id': self.user.id}), {
            'body': 'Hi me',
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('chat_list'))
        self.assertEqual(Message.objects.count(), 0)
