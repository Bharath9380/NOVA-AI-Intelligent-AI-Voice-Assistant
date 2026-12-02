import os
import json
import logging
from pathlib import Path

import sounddevice as sd
import numpy as np
from vosk import Model, KaldiRecognizer

logger = logging.getLogger(__name__)

# Default Vosk model path - can be overridden via VOSK_MODEL_PATH env var
DEFAULT_MODEL_PATH = os.path.join(
    os.path.expanduser("~"),
    ".vosk_models",
    "vosk-model-small-en-us-0.15",
)

# Cache for loaded models to avoid repeated loading
_model_cache = {}


def get_vosk_service():
    """Create and return a VoskService instance."""
    return VoskService()


class VoskService:
    """Offline speech recognition using Vosk API."""

    def __init__(self, model_path=None):
        self.model_path = model_path or os.environ.get("VOSK_MODEL_PATH", DEFAULT_MODEL_PATH)
        self._model = None
        self._sample_rate = 16000

    def load_model(self):
        """Load the Vosk model, caching it for future use."""
        model_key = self.model_path
        if model_key in _model_cache:
            logger.debug("Using cached Vosk model")
            self._model = _model_cache[model_key]
            return

        if not os.path.exists(self.model_path):
            logger.warning("Vosk model not found at %s", self.model_path)
            self._model = None
            return

        try:
            self._model = Model(self.model_path)
            _model_cache[model_key] = self._model
            logger.info("Vosk model loaded from %s", self.model_path)
        except Exception as e:
            logger.error("Failed to load Vosk model: %s", str(e))
            self._model = None

    def is_model_loaded(self):
        """Check if the Vosk model is loaded and ready."""
        return self._model is not None

    def set_sample_rate(self, sample_rate):
        """Set the audio sample rate."""
        self._sample_rate = sample_rate

    def recognize(self, audio_data):
        """Recognize speech from audio data.

        Args:
            audio_data: numpy array of int16 audio samples

        Returns:
            recognized text (str), or empty string if recognition fails
        """
        if not self.is_model_loaded():
            return ""

        try:
            if audio_data.dtype != np.int16:
                audio_data = audio_data.astype(np.int16)

            audio_bytes = audio_data.tobytes()

            recognizer = KaldiRecognizer(self._model, self._sample_rate)

            if len(audio_bytes) > 0:
                if recognizer.AcceptWaveform(audio_bytes):
                    result = json.loads(recognizer.Result())
                    text = result.get("text", "")
                    return text.strip()

            result = json.loads(recognizer.FinalResult())
            text = result.get("text", "")
            return text.strip()

        except Exception as e:
            logger.error("Vosk recognition error: %s", str(e))
            return ""

    def list_microphones(self):
        """List available audio input devices."""
        return sd.query_devices()


# Convenience function for quick usage
def recognize_microphone_audio(sample_rate=16000, duration=5):
    """Record audio from microphone and recognize it.

    Args:
        sample_rate: Audio sample rate in Hz
        duration: Recording duration in seconds

    Returns:
        Recognized text (str)
    """
    import sounddevice as sd

    try:
        num_frames = int(sample_rate * duration)
        audio = sd.rec(num_frames, samplerate=sample_rate, channels=1, dtype="int16")
        sd.wait()

        audio_data = np.frombuffer(sd.wait(), dtype=np.int16)

        service = VoskService()
        return service.recognize(audio_data)

    except Exception as e:
        logger.error("Microphone recognition error: %s", str(e))
        return ""
