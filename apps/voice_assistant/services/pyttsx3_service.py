import logging
import os

logger = logging.getLogger(__name__)

# Default TTS settings
DEFAULT_VOICE_RATE = 175
DEFAULT_VOICE_VOLUME = 100

# Audio directory
AUDIO_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'media', 'audio'
)
os.makedirs(AUDIO_DIR, exist_ok=True)


class pyttsx3Service:
    """pyttsx3 offline text-to-speech service."""
    
    def __init__(self):
        self._engine = None
        self._rate = DEFAULT_VOICE_RATE
        self._volume = DEFAULT_VOICE_VOLUME
    
    def _get_engine(self):
        """Get or initialize the pyttsx3 engine."""
        if self._engine is None:
            try:
                import pyttsx3
                self._engine = pyttsx3.init()
                self._engine.setProperty('rate', self._rate)
                self._engine.setProperty('volume', self._volume / 100)
            except ImportError:
                logger.error('pyttsx3 not available')
                self._engine = None
        return self._engine
    
    def is_available(self):
        """Check if pyttsx3 is available."""
        return self._engine is not None
    
    def set_rate(self, rate):
        """Set the speech rate."""
        self._rate = rate
        if self._engine:
            self._engine.setProperty('rate', rate)
    
    def set_volume(self, volume):
        """Set the volume (0-100)."""
        self._volume = volume
        if self._engine:
            self._engine.setProperty('volume', self._volume / 100)
    
    def generate(self, text, filename=None):
        """Generate speech using pyttsx3.
        
        Args:
            text: The text to convert to speech
            filename: Optional filename to save the audio to
            
        Returns:
            dict with 'success': True/False and 'audio_url' or 'error'
        """
        if not self.is_available():
            return {
                'success': False,
                'error': 'pyttsx3 not available'
            }
        
        try:
            engine = self._get_engine()
            
            if filename is None:
                filename = f'tts_{os.urandom(8).hex()}.wav'
            
            filepath = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'media', 'audio', filename
            )
            
            # Save to file
            engine.save_to_file(text, filepath)
            engine.runAndWait()
            
            audio_url = f'/media/audio/{filename}'
            
            return {
                'success': True,
                'audio_url': audio_url,
                'filename': filename
            }
        except Exception as e:
            logger.error(f'pyttsx3 error: {str(e)}')
            return {
                'success': False,
                'error': str(e)
            }