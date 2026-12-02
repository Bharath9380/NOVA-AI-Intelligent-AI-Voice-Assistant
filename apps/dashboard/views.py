from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json
import logging

from apps.ai_models.services.hf_image_service import HuggingFaceImageService

logger = logging.getLogger(__name__)


def dashboard_index(request):
    return render(request, "dashboard/index.html")


class ImageGenerationService:
    """Helper class to get the HF image service instance."""
    
    @staticmethod
    def get_service():
        return HuggingFaceImageService()


@method_decorator(csrf_exempt, name='dispatch')
class GenerateImageView(View):
    """Handle AI image generation requests."""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            prompt = data.get('prompt', '').strip()
            
            if not prompt:
                return JsonResponse({
                    'success': False,
                    'error': 'Prompt is required.'
                }, status=400)
            
            service = ImageGenerationService.get_service()
            result = service.generate_image(prompt)
            
            if result['success']:
                return HttpResponse(
                    result['image_data'],
                    content_type=result['content_type'],
                    headers={
                        'Content-Disposition': f'inline; filename="generated-image.png"'
                    }
                )
            else:
                return JsonResponse({
                    'success': False,
                    'error': result['error']
                }, status=400)
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON data.'
            }, status=400)
        except Exception as e:
            logger.error(f'Generate image error: {str(e)}')
            return JsonResponse({
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }, status=500)
    
    def get(self, request):
        """Render the image generation form."""
        return render(request, "dashboard/image_generation.html")


def generate_image_ajax(request):
    """AJAX endpoint for image generation."""
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'error': 'POST method required.'
        }, status=405)
    
    try:
        data = json.loads(request.body)
        prompt = data.get('prompt', '').strip()
        
        if not prompt:
            return JsonResponse({
                'success': False,
                'error': 'Prompt is required.'
            }, status=400)
        
        service = ImageGenerationService.get_service()
        result = service.generate_image(prompt)

        if result['success']:
            import base64
            base64_image = base64.b64encode(result['image_data']).decode('utf-8')
            return JsonResponse({
                'success': True,
                'image_base64': base64_image,
                'content_type': result.get('content_type', 'image/png'),
                'message': 'Image generated successfully!'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': result['error']
            }, status=400)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data.'
        }, status=400)
    except Exception as e:
        logger.error(f'AJAX generate image error: {str(e)}')
        return JsonResponse({
            'success': False,
            'error': f'Unexpected error: {str(e)}'
        }, status=500)
