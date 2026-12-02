import io
import logging
import os
import random
from urllib.parse import quote

import requests
from dotenv import load_dotenv
from huggingface_hub import InferenceClient
from huggingface_hub.inference._providers import get_provider_helper

load_dotenv()

logger = logging.getLogger(__name__)


def _detect_image_content_type(image_bytes: bytes) -> str:
    """Detect image MIME type from magic bytes."""
    if image_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if image_bytes.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if image_bytes.startswith(b'RIFF') and image_bytes[8:12] == b'WEBP':
        return 'image/webp'
    return 'image/png'


def _is_valid_image_bytes(image_bytes: bytes) -> bool:
    """Check whether bytes start with a known raster image signature."""
    return (
        image_bytes.startswith(b'\x89PNG\r\n\x1a\n')
        or image_bytes.startswith(b'\xff\xd8\xff')
        or (image_bytes.startswith(b'RIFF') and image_bytes[8:12] == b'WEBP')
    )


class HuggingFaceImageService:
    """
    Service for generating images using Hugging Face Inference API,
    with automatic fallback to free Pollinations text-to-image generation
    when Hugging Face credits or rate limits are exceeded.
    """

    POLLINATIONS_BASE_URL = 'https://image.pollinations.ai/prompt/'

    def __init__(self, token=None, model_id=None, timeout=60):
        load_dotenv()
        self.hf_token = token or os.environ.get('HF_TOKEN', '')
        self.model_id = model_id or os.environ.get('HF_MODEL_ID', '')
        self.timeout = timeout

        if not self.hf_token:
            logger.warning('HF_TOKEN not set in environment variables')
        if not self.model_id:
            logger.warning('HF_MODEL_ID not set in environment variables')

    def _build_client(self, timeout=None):
        """Create an InferenceClient configured with token, model, and timeout."""
        return InferenceClient(
            model=self.model_id,
            token=self.hf_token,
            timeout=timeout if timeout is not None else self.timeout,
        )

    @property
    def client(self):
        """Lazy-initialized InferenceClient."""
        if not hasattr(self, '_client'):
            self._client = self._build_client()
        return self._client

    def _request_raw_image_bytes(self, client: InferenceClient, prompt: str) -> bytes:
        """Fetch raw image bytes via huggingface_hub provider helper without requiring Pillow."""
        provider_helper = get_provider_helper(
            client.provider,
            task='text-to-image',
            model=self.model_id,
        )
        request_parameters = provider_helper.prepare_request(
            inputs=prompt,
            parameters={},
            headers=client.headers,
            model=self.model_id,
            api_key=client.token,
        )
        response = client._inner_post(request_parameters)
        return provider_helper.get_response(response, request_parameters)

    def _generate_via_pollinations(self, prompt: str, timeout: int = 60):
        """Generate an image for free via Pollinations.ai."""
        encoded_prompt = quote(prompt.strip(), safe='')
        seed = random.randint(1, 2_147_483_647)
        url = f'{self.POLLINATIONS_BASE_URL}{encoded_prompt}'
        response = requests.get(
            url,
            params={
                'width': 768,
                'height': 768,
                'nologo': 'true',
                'seed': seed,
            },
            timeout=timeout,
        )
        response.raise_for_status()

        image_data = response.content
        header_type = (response.headers.get('content-type') or '').split(';')[0].strip().lower()
        if not image_data or (not header_type.startswith('image/') and not _is_valid_image_bytes(image_data)):
            raise ValueError('Pollinations returned non-image content.')

        content_type = _detect_image_content_type(image_data)
        if header_type.startswith('image/') and not _is_valid_image_bytes(image_data):
            content_type = header_type

        return {
            'success': True,
            'image_data': image_data,
            'content_type': content_type,
            'provider': 'pollinations',
        }

    @staticmethod
    def _should_fallback(error_msg: str) -> bool:
        """Return True when Hugging Face fails due to credits, rate limits, or deprecated endpoints."""
        lower = error_msg.lower()
        return any(
            token in lower
            for token in ('402', 'payment required', 'credits', 'rate', '429', '410', 'deprecated')
        )

    def _format_hf_error(self, error_msg: str) -> str:
        """Map raw Hugging Face error messages to user-friendly explanations."""
        if '401' in error_msg or 'Unauthorized' in error_msg:
            return 'Invalid Hugging Face API token. Please check your HF_TOKEN in .env.'
        if '404' in error_msg or 'Not found' in error_msg:
            return 'Model not found. Please check HF_MODEL_ID in .env.'
        if '403' in error_msg or 'Forbidden' in error_msg:
            return 'Access denied. Please ensure your HF_TOKEN has Inference API permissions.'
        if 'timeout' in error_msg.lower():
            return 'Request timed out. The model may be taking too long to generate the image.'
        if '402' in error_msg or 'credits' in error_msg.lower() or 'rate' in error_msg.lower():
            return 'Inference credits exceeded or rate limit exceeded. Please check your Hugging Face account.'
        return error_msg

    def generate_image(self, prompt, timeout=60):
        """
        Generate an image from a text prompt.
        Uses Hugging Face Inference API when configured and falls back to
        free Pollinations generation if HF credits/limits are exceeded or unconfigured.
        """
        hf_error = None

        if self.hf_token and self.model_id:
            try:
                client = self._build_client(timeout=timeout)

                try:
                    import PIL  # noqa: F401
                    has_pil = True
                except ImportError:
                    has_pil = False

                if has_pil:
                    image = client.text_to_image(prompt)
                    if not image:
                        raise ValueError('Model returned no image data.')
                    if hasattr(image, 'save'):
                        buffer = io.BytesIO()
                        image.save(buffer, format='PNG')
                        image_data = buffer.getvalue()
                        content_type = 'image/png'
                    elif isinstance(image, bytes):
                        image_data = image
                        content_type = _detect_image_content_type(image_data)
                    else:
                        image_data = bytes(image)
                        content_type = _detect_image_content_type(image_data)
                else:
                    image_data = self._request_raw_image_bytes(client, prompt)
                    if not image_data:
                        raise ValueError('Model returned no image data.')
                    content_type = _detect_image_content_type(image_data)

                return {
                    'success': True,
                    'image_data': image_data,
                    'content_type': content_type,
                    'provider': 'huggingface',
                }
            except Exception as e:
                hf_error = str(e)
                logger.warning(f'Hugging Face image generation failed ({hf_error}); checking fallback.')
                if not self._should_fallback(hf_error):
                    return {
                        'success': False,
                        'error': self._format_hf_error(hf_error),
                    }
        else:
            logger.info('HF_TOKEN or HF_MODEL_ID missing; using free Pollinations fallback.')

        try:
            return self._generate_via_pollinations(prompt, timeout=timeout)
        except Exception as fallback_exc:
            logger.error(f'Fallback image generation error: {fallback_exc}')
            if hf_error:
                return {
                    'success': False,
                    'error': f'{self._format_hf_error(hf_error)} Fallback image service also failed: {fallback_exc}',
                }
            return {
                'success': False,
                'error': f'Image generation failed: {fallback_exc}',
            }

    def generate_image_sync(self, prompt, timeout=60):
        """Synchronous alias for generate_image."""
        return self.generate_image(prompt, timeout=timeout)
