import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Call

User = get_user_model()


class CallStartTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.alice = User.objects.create_user(username='alice', password='pass12345')
        self.bob = User.objects.create_user(username='bob', password='pass12345')

    def test_start_requires_login(self):
        response = self.client.post(reverse('call_start', args=[self.bob.id]))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_start_creates_ringing_call(self):
        self.client.login(username='alice', password='pass12345')
        response = self.client.post(reverse('call_start', args=[self.bob.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['ok'])
        call = Call.objects.get()
        self.assertEqual(call.caller, self.alice)
        self.assertEqual(call.callee, self.bob)
        self.assertEqual(call.status, 'ringing')

    def test_cannot_call_yourself(self):
        self.client.login(username='alice', password='pass12345')
        response = self.client.post(reverse('call_start', args=[self.alice.id]))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])

    def test_double_click_reuses_ringing_call(self):
        self.client.login(username='alice', password='pass12345')
        self.client.post(reverse('call_start', args=[self.bob.id]))
        self.client.post(reverse('call_start', args=[self.bob.id]))
        self.assertEqual(Call.objects.count(), 1)

    def test_nonexistent_callee_404(self):
        self.client.login(username='alice', password='pass12345')
        response = self.client.post(reverse('call_start', args=[999999]))
        self.assertEqual(response.status_code, 404)


class CallSignalingTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.alice = User.objects.create_user(username='alice', password='pass12345')
        self.bob = User.objects.create_user(username='bob', password='pass12345')
        self.eve = User.objects.create_user(username='eve', password='pass12345')
        self.call = Call.objects.create(caller=self.alice, callee=self.bob)

    def _login(self, username):
        self.client.login(username=username, password='pass12345')

    def test_incoming_only_for_callee(self):
        self._login('bob')
        response = self.client.get(reverse('call_incoming'))
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertEqual(len(data['calls']), 1)
        self.assertEqual(data['calls'][0]['peer']['username'], 'alice')
        self._login('eve')
        response = self.client.get(reverse('call_incoming'))
        self.assertEqual(response.json()['calls'], [])

    def test_poll_forbidden_for_non_participant(self):
        self._login('eve')
        response = self.client.get(reverse('call_poll', args=[self.call.id]))
        self.assertEqual(response.status_code, 403)

    def test_poll_requires_login(self):
        response = self.client.get(reverse('call_poll', args=[self.call.id]))
        self.assertEqual(response.status_code, 302)

    def test_offer_only_by_caller(self):
        self._login('bob')
        response = self.client.post(reverse('call_offer', args=[self.call.id]), {'sdp': 'x'})
        self.assertEqual(response.status_code, 403)
        self._login('alice')
        response = self.client.post(reverse('call_offer', args=[self.call.id]), {'sdp': 'OFFER'})
        self.assertTrue(response.json()['ok'])
        self.call.refresh_from_db()
        self.assertEqual(self.call.offer, 'OFFER')

    def test_answer_sets_active(self):
        self._login('bob')
        response = self.client.post(reverse('call_answer', args=[self.call.id]), {'sdp': 'ANSWER'})
        self.assertTrue(response.json()['ok'])
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, 'active')
        self.assertEqual(self.call.answer, 'ANSWER')
        self.assertIsNotNone(self.call.answered_at)

    def test_answer_by_caller_forbidden(self):
        self._login('alice')
        response = self.client.post(reverse('call_answer', args=[self.call.id]), {'sdp': 'x'})
        self.assertEqual(response.status_code, 403)

    def test_ice_append_and_visible_in_poll(self):
        candidates = [{'candidate': 'cand1', 'sdpMid': '0'}]
        self._login('alice')
        response = self.client.post(
            reverse('call_ice', args=[self.call.id]),
            {'candidates': json.dumps(candidates)},
        )
        self.assertTrue(response.json()['ok'])
        self._login('bob')
        poll = self.client.get(reverse('call_poll', args=[self.call.id])).json()
        self.assertEqual(poll['call']['ice_from_caller'], candidates)
        self.assertEqual(poll['call']['ice_from_callee'], [])

    def test_ice_invalid_payload(self):
        self._login('alice')
        response = self.client.post(reverse('call_ice', args=[self.call.id]), {'candidates': 'nope'})
        self.assertEqual(response.status_code, 400)

    def test_decline_sets_declined(self):
        self._login('bob')
        response = self.client.post(reverse('call_end', args=[self.call.id]), {'reason': 'declined'})
        self.assertTrue(response.json()['ok'])
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, 'declined')
        self.assertEqual(self.call.end_reason, 'declined')

    def test_caller_hangup_ends(self):
        self._login('alice')
        self.client.post(
            reverse('call_end', args=[self.call.id]), {'reason': 'cancelled'}
        )
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, 'cancelled')
        self.assertIsNotNone(self.call.ended_at)

    def test_missed(self):
        self._login('bob')
        self.client.post(reverse('call_end', args=[self.call.id]), {'reason': 'missed'})
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, 'missed')

    def test_invalid_reason_rejected(self):
        self._login('bob')
        response = self.client.post(reverse('call_end', args=[self.call.id]), {'reason': 'nope'})
        self.assertEqual(response.status_code, 400)
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, 'ringing')

    def test_ended_call_not_ringing_anymore(self):
        self._login('bob')
        self.client.post(reverse('call_end', args=[self.call.id]), {'reason': 'missed'})
        self._login('bob')
        response = self.client.get(reverse('call_incoming')).json()
        self.assertEqual(response['calls'], [])

    def test_callee_sees_offer_in_poll(self):
        self._login('alice')
        self.client.post(reverse('call_offer', args=[self.call.id]), {'sdp': 'OFFER'})
        self._login('bob')
        poll = self.client.get(reverse('call_poll', args=[self.call.id])).json()
        self.assertEqual(poll['call']['offer'], 'OFFER')

    def test_answer_visible_to_caller_in_poll(self):
        self._login('bob')
        self.client.post(reverse('call_answer', args=[self.call.id]), {'sdp': 'ANSWER'})
        self._login('alice')
        poll = self.client.get(reverse('call_poll', args=[self.call.id])).json()
        self.assertEqual(poll['call']['answer'], 'ANSWER')
        self.assertEqual(poll['call']['status'], 'active')