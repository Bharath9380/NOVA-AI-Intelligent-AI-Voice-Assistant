import json
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.test import Client, TestCase

from apps.conversations.models import Conversation, Message


class ConversationPersistenceTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_conversations_page_accessible_without_login_redirect(self):
        response = self.client.get('/conversations/')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('/accounts/login/', response.get('Location', ''))
        html = response.content.decode('utf-8')
        self.assertIn('id="conversations-page"', html)
        self.assertIn('id="conversation-search"', html)
        self.assertIn('New Chat', html)

    @patch('apps.accounts.views.get_openrouter_service')
    def test_chat_api_saves_separate_conversations_and_messages(self, mock_get_service):
        mock_service = MagicMock()
        mock_service.generate_response.side_effect = ['Hello human!', 'Follow-up reply', 'Second chat reply']
        mock_get_service.return_value = mock_service

        # 1. First message creates Conversation 1 with title from first prompt
        resp1 = self.client.post(
            '/accounts/chat-api/',
            data=json.dumps({
                'message': 'Explain Django models briefly',
                'model': 'meta-llama/llama-3.2-3b-instruct',
                'persona': 'coding',
            }),
            content_type='application/json',
        )
        self.assertEqual(resp1.status_code, 200)
        data1 = resp1.json()
        self.assertTrue(data1['success'])
        conv1_id = data1['conversation_id']

        conv1 = Conversation.objects.get(id=conv1_id)
        self.assertEqual(conv1.title, 'Explain Django models briefly')
        self.assertEqual(conv1.persona, 'coding')
        self.assertEqual(conv1.messages.count(), 2)

        # 2. Follow-up message appends to Conversation 1
        resp2 = self.client.post(
            '/accounts/chat-api/',
            data=json.dumps({
                'message': 'Show an example',
                'model': 'meta-llama/llama-3.2-3b-instruct',
                'persona': 'coding',
                'conversation_id': conv1_id,
            }),
            content_type='application/json',
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp2.json()['conversation_id'], conv1_id)
        self.assertEqual(conv1.messages.count(), 4)

        # 3. Starting a new chat (no conversation_id) creates Conversation 2 without overwriting Conversation 1
        resp3 = self.client.post(
            '/accounts/chat-api/',
            data=json.dumps({
                'message': 'Tell me a fun fact',
                'model': 'meta-llama/llama-3.2-3b-instruct',
                'persona': 'normal',
            }),
            content_type='application/json',
        )
        self.assertEqual(resp3.status_code, 200)
        conv2_id = resp3.json()['conversation_id']
        self.assertNotEqual(conv1_id, conv2_id)
        self.assertEqual(Conversation.objects.count(), 2)
        self.assertEqual(conv1.messages.count(), 4)
        self.assertEqual(Conversation.objects.get(id=conv2_id).messages.count(), 2)

        # 4. Latest conversation appears first in /conversations/
        list_resp = self.client.get('/conversations/')
        self.assertEqual(list_resp.status_code, 200)
        list_html = list_resp.content.decode('utf-8')
        self.assertLess(
            list_html.index('Tell me a fun fact'),
            list_html.index('Explain Django models briefly'),
        )

        # 5. History endpoint returns full message history
        hist_resp = self.client.get(f'/conversation/history/{conv1_id}/')
        self.assertEqual(hist_resp.status_code, 200)
        hist_data = hist_resp.json()
        self.assertTrue(hist_data['success'])
        self.assertEqual(len(hist_data['messages']), 4)
        self.assertEqual(hist_data['messages'][0]['role'], 'user')
        self.assertEqual(hist_data['messages'][0]['content'], 'Explain Django models briefly')
        self.assertEqual(hist_data['messages'][1]['role'], 'assistant')
        self.assertEqual(hist_data['messages'][1]['content'], 'Hello human!')

        # 6. Reopening via /chat/new/?conversation_id=... and /chat/<id>/ passes initial_conversation_id
        reopen_resp = self.client.get(f'/chat/new/?conversation_id={conv1_id}')
        self.assertEqual(reopen_resp.status_code, 200)
        self.assertIn(f'let conversationId = {conv1_id};', reopen_resp.content.decode('utf-8'))

        detail_resp = self.client.get(f'/chat/{conv1_id}/')
        self.assertEqual(detail_resp.status_code, 200)
        self.assertIn(f'let conversationId = {conv1_id};', detail_resp.content.decode('utf-8'))

    @patch('apps.accounts.views.get_openrouter_service')
    def test_rename_pin_and_delete_conversation(self, mock_get_service):
        mock_service = MagicMock()
        mock_service.generate_response.return_value = 'Reply'
        mock_get_service.return_value = mock_service

        r1 = self.client.post(
            '/accounts/chat-api/',
            data=json.dumps({'message': 'First chat', 'model': 'meta-llama/llama-3.2-3b-instruct'}),
            content_type='application/json',
        ).json()
        r2 = self.client.post(
            '/accounts/chat-api/',
            data=json.dumps({'message': 'Second chat', 'model': 'meta-llama/llama-3.2-3b-instruct'}),
            content_type='application/json',
        ).json()

        conv1_id = r1['conversation_id']
        conv2_id = r2['conversation_id']

        # Rename
        rename_resp = self.client.post(
            '/conversation/rename/',
            data=json.dumps({'conversation_id': conv1_id, 'title': 'Renamed Chat'}),
            content_type='application/json',
        )
        self.assertEqual(rename_resp.status_code, 200)
        self.assertEqual(Conversation.objects.get(id=conv1_id).title, 'Renamed Chat')

        # Pin
        pin_resp = self.client.post(
            '/conversation/pin/',
            data=json.dumps({'conversation_id': conv1_id, 'is_pinned': True}),
            content_type='application/json',
        )
        self.assertEqual(pin_resp.status_code, 200)
        self.assertTrue(Conversation.objects.get(id=conv1_id).is_pinned)

        # Delete conv1 does not affect conv2
        del_resp = self.client.post(
            '/conversation/delete/',
            data=json.dumps({'conversation_id': conv1_id}),
            content_type='application/json',
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertFalse(Conversation.objects.filter(id=conv1_id).exists())
        self.assertTrue(Conversation.objects.filter(id=conv2_id).exists())
        self.assertEqual(Conversation.objects.get(id=conv2_id).messages.count(), 2)

    def test_session_and_user_ownership_isolation(self):
        user_a = User.objects.create_user(username='alice', password='password123')
        user_b = User.objects.create_user(username='bob', password='password123')
        conv_a = Conversation.objects.create(user=user_a, title='Alice Secret')
        Message.objects.create(conversation=conv_a, role='user', content='Alice message')
        conv_other_anon = Conversation.objects.create(
            user=None,
            session_key='other_session_key_12345',
            title='Other Anon Chat',
        )

        # Anonymous client cannot access Alice's or another anon session's chat
        self.assertEqual(self.client.get(f'/conversation/history/{conv_a.id}/').status_code, 404)
        self.assertEqual(self.client.get(f'/conversation/history/{conv_other_anon.id}/').status_code, 404)
        self.assertEqual(
            self.client.post(
                '/conversation/delete/',
                data=json.dumps({'conversation_id': conv_a.id}),
                content_type='application/json',
            ).status_code,
            404,
        )
        self.assertTrue(Conversation.objects.filter(id=conv_a.id).exists())

        # Bob logged in cannot see or modify Alice's chat
        self.client.login(username='bob', password='password123')
        self.assertEqual(self.client.get(f'/conversation/history/{conv_a.id}/').status_code, 404)
        self.assertNotIn('Alice Secret', self.client.get('/conversations/').content.decode('utf-8'))

        # Alice logged in can see and load her own chat
        self.client.login(username='alice', password='password123')
        alice_list = self.client.get('/conversations/')
        self.assertEqual(alice_list.status_code, 200)
        self.assertIn('Alice Secret', alice_list.content.decode('utf-8'))
        alice_hist = self.client.get(f'/conversation/history/{conv_a.id}/')
        self.assertEqual(alice_hist.status_code, 200)
        self.assertEqual(alice_hist.json()['messages'][0]['content'], 'Alice message')

    def test_claim_legacy_nova_session_migrates_only_matching_anonymous_chats(self):
        legacy_conv = Conversation.objects.create(
            user=None,
            session_key='nova_123456_abcdef',
            title='Legacy Chat',
        )
        other_conv = Conversation.objects.create(
            user=None,
            session_key='nova_999999_other',
            title='Someone Else Chat',
        )

        resp = self.client.post(
            '/conversation/claim-session/',
            data=json.dumps({'legacy_session_key': 'nova_123456_abcdef'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['migrated'], 1)

        list_html = self.client.get('/conversations/').content.decode('utf-8')
        self.assertIn('Legacy Chat', list_html)
        self.assertNotIn('Someone Else Chat', list_html)
        legacy_conv.refresh_from_db()
        other_conv.refresh_from_db()
        self.assertEqual(other_conv.session_key, 'nova_999999_other')
