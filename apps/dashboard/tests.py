import base64
import json
from unittest.mock import MagicMock, patch

from django.test import Client, TestCase

from apps.ai_models.services.hf_image_service import HuggingFaceImageService


class ImageGenerationTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_new_chat_page_renders_image_button_styles_and_script(self):
        response = self.client.get('/chat/new/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')
        self.assertIn('id="generate-image-btn"', html)
        self.assertIn('.generate-image-btn', html)
        self.assertIn('/api/generate-image/', html)
        self.assertIn('csrfmiddlewaretoken', html)

    def test_generate_image_ajax_requires_prompt(self):
        response = self.client.post(
            '/api/generate-image/',
            data=json.dumps({'prompt': '   '}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data['success'])
        self.assertIn('Prompt is required', data['error'])

    @patch('apps.dashboard.views.HuggingFaceImageService')
    def test_generate_image_ajax_success(self, mock_service_cls):
        png_bytes = b'\x89PNG\r\n\x1a\nfakepng'
        mock_service = MagicMock()
        mock_service.generate_image.return_value = {
            'success': True,
            'image_data': png_bytes,
            'content_type': 'image/png',
        }
        mock_service_cls.return_value = mock_service

        response = self.client.post(
            '/api/generate-image/',
            data=json.dumps({'prompt': 'a red sports car'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['content_type'], 'image/png')
        self.assertEqual(base64.b64decode(data['image_base64']), png_bytes)
        mock_service.generate_image.assert_called_once_with('a red sports car')

    @patch('apps.ai_models.services.hf_image_service.get_provider_helper')
    @patch('apps.ai_models.services.hf_image_service.InferenceClient')
    def test_hf_service_raw_bytes_without_pil(self, mock_client_cls, mock_get_helper):
        jpeg_bytes = b'\xff\xd8\xff\xe0fakejpeg'
        mock_client = MagicMock()
        mock_client.provider = None
        mock_client.headers = {}
        mock_client.token = 'hf_test_token'
        mock_client._inner_post.return_value = b'raw'
        mock_client_cls.return_value = mock_client

        mock_helper = MagicMock()
        mock_helper.prepare_request.return_value = {'url': 'https://example.com'}
        mock_helper.get_response.return_value = jpeg_bytes
        mock_get_helper.return_value = mock_helper

        service = HuggingFaceImageService(token='hf_test_token', model_id='black-forest-labs/FLUX.1-schnell')
        result = service.generate_image('a sports car', timeout=45)

        self.assertTrue(result['success'])
        self.assertEqual(result['image_data'], jpeg_bytes)
        self.assertEqual(result['content_type'], 'image/jpeg')
        self.assertEqual(result['provider'], 'huggingface')
        mock_client_cls.assert_called_once_with(
            model='black-forest-labs/FLUX.1-schnell',
            token='hf_test_token',
            timeout=45,
        )

    @patch('apps.ai_models.services.hf_image_service.requests.get')
    @patch('apps.ai_models.services.hf_image_service.get_provider_helper')
    @patch('apps.ai_models.services.hf_image_service.InferenceClient')
    def test_hf_402_falls_back_to_pollinations(self, mock_client_cls, mock_get_helper, mock_requests_get):
        mock_client = MagicMock()
        mock_client.provider = None
        mock_client.headers = {}
        mock_client.token = 'hf_test_token'
        mock_client._inner_post.side_effect = RuntimeError(
            "402 Payment Required: Purchase pre-paid credits to continue using Inference Providers."
        )
        mock_client_cls.return_value = mock_client

        mock_helper = MagicMock()
        mock_helper.prepare_request.return_value = {'url': 'https://router.huggingface.co/fal-ai'}
        mock_get_helper.return_value = mock_helper

        jpeg_bytes = b'\xff\xd8\xff\xe1fake_pollinations_jpeg'
        mock_resp = MagicMock()
        mock_resp.content = jpeg_bytes
        mock_resp.headers = {'content-type': 'image/jpeg'}
        mock_resp.raise_for_status.return_value = None
        mock_requests_get.return_value = mock_resp

        service = HuggingFaceImageService(token='hf_test_token', model_id='black-forest-labs/FLUX.1-schnell')
        result = service.generate_image('generate a red car image')

        self.assertTrue(result['success'])
        self.assertEqual(result['image_data'], jpeg_bytes)
        self.assertEqual(result['content_type'], 'image/jpeg')
        self.assertEqual(result['provider'], 'pollinations')
        mock_requests_get.assert_called_once()
