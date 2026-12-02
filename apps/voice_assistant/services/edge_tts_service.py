import edge_tts
import os
import logging
import asyncio

logger = logging.getLogger(__name__)

# Default voice - Indian English Female
DEFAULT_VOICE = 'en-IN-NeerjaNeural'

# Audio directory - stored in project media directory
AUDIO_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'media', 'audio'
)
os.makedirs(AUDIO_DIR, exist_ok=True)


class EdgeTTSService:
    """Edge-TTS service for text-to-speech generation."""
    
    def __init__(self, voice=None):
        self.voice = voice or os.environ.get('EDGE_TTS_VOICE', DEFAULT_VOICE)
    
    async def generate(self, text, filename=None):
        """Generate speech from text using Edge-TTS.
        
        Args:
            text: The text to convert to speech
            filename: Optional filename to save the audio to
            
        Returns:
            dict with 'success': True/False and 'audio_url' or 'error'
        """
        try:
            communicate = edge_tts.Communicate(text, self.voice)
            
            if filename is None:
                filename = f'tts_{os.urandom(8).hex()}.mp3'
            
            filepath = os.path.join(AUDIO_DIR, filename)
            
            # Generate and save audio
            await communicate.save(filepath)
            
            # Return the audio URL
            audio_url = f'/media/audio/{filename}'
            
            return {
                'success': True,
                'audio_url': audio_url,
                'filename': filename
            }
        except Exception as e:
            logger.error(f'Edge-TTS error: {str(e)}')
            return {
                'success': False,
                'error': str(e)
            }
    
    @classmethod
    def get_available_voices(cls):
        """Get list of available Edge-TTS voices."""
        return [
            'en-IN-NeerjaNeural',  # Default - Indian English Female
            'en-IN-PrabhatNeural',  # Indian English Male
            'en-US-JennyNeural',  # US English Female
            'en-US-SteveNeural',  # US English Male
            'en-GB-LibbyNeural',  # UK English Female
            'en-GB-EdwardNeural',  # UK English Male
        ]


class TTSFallback:
    """Fallback TTS using local engines when Edge-TTS is unavailable."""
    
    @staticmethod
    def is_edge_tts_available():
        """Check if edge-tts is available."""
        try:
            import edge_tts
            return True
        except ImportError:
            return False
    
    @staticmethod
    def is_pyttsx3_available():
        """Check if pyttsx3 is available."""
        try:
            import pyttsx3
            return True
        except ImportError:
            return False