from django.db import models

from django.db import models
from django.contrib.auth.models import User
from apps.conversations.models import Conversation, Message


class VoiceInteraction(models.Model):
    """History of voice interactions with the assistant."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='voice_interactions')
    conversation = models.ForeignKey(
        Conversation, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='voice_interactions'
    )
    
    # Voice command details
    wake_word_detected = models.BooleanField(default=False)
    command_text = models.TextField(blank=True)
    intent_classified = models.CharField(max_length=50, blank=True)
    confidence_score = models.FloatField(default=0.0)
    
    # Voice input/output
    audio_duration = models.FloatField(default=0.0, help_text="Seconds")
    text_recognized = models.TextField(blank=True)
    tts_text = models.TextField(blank=True)
    tts_success = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Voice Interaction"
        verbose_name_plural = "Voice Interactions"
        ordering = ['-created_at']

    def __str__(self):
        return f"Voice: {self.intent_classified or 'unknown'} at {self.created_at.strftime('%H:%M:%S')}"


class VoiceProfile(models.Model):
    """User's voice profile and settings."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='voice_profile')
    
    # Voice gender preference
    gender_preference = models.CharField(
        max_length=20,
        default='male',
        choices=[('male', 'Male'), ('female', 'Female')]
    )
    
    # Voice rate and volume
    preferred_rate = models.IntegerField(default=175)
    preferred_volume = models.IntegerField(default=100)
    
    # Wake word setting
    wake_word = models.CharField(max_length=50, default='india')
    
    # Voice engine preference
    tts_engine = models.CharField(
        max_length=20,
        default='edge_tts',
        choices=[('edge_tts', 'Edge-TTS'), ('pyttsx3', 'pyttsx3 Offline')]
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Voice Profile"
        verbose_name_plural = "Voice Profiles"

    def __str__(self):
        return f"Voice Profile for {self.user.username}"


class SystemCommandLog(models.Model):
    """Log of system control commands executed."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='system_commands')
    
    command_type = models.CharField(max_length=50, choices=[
        ('volume_up', 'Volume Up'),
        ('volume_down', 'Volume Down'),
        ('volume_mute', 'Volume Mute'),
        ('screenshot', 'Screenshot'),
        ('open_app', 'Open Application'),
        ('shutdown', 'Shutdown'),
        ('restart', 'Restart'),
        ('sleep', 'Sleep'),
        ('lock', 'Lock'),
    ])
    
    command_success = models.BooleanField(default=True)
    command_details = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "System Command Log"
        verbose_name_plural = "System Command Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.command_type} - {'Success' if self.command_success else 'Failed'} at {self.created_at.strftime('%H:%M:%S')}"
