from django.db import models

from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """Extended user profile for NOVA AI."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')

    # Voice settings
    voice_id = models.IntegerField(default=1, help_text="0 = Male, 1 = Female")
    voice_rate = models.IntegerField(default=175, help_text="Words per minute")
    voice_volume = models.IntegerField(default=100, help_text="Percentage 0-100")

    # UI preferences
    theme = models.CharField(max_length=10, default='dark', choices=[
        ('dark', 'Dark'),
        ('light', 'Light'),
    ])

    # Privacy settings
    remember_conversations = models.BooleanField(default=True)
    auto_save_memory = models.BooleanField(default=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"Profile for {self.user.username}"


class UserPreference(models.Model):
    """User preferences for AI models and settings."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='ai_preferences')

    # AI model selection
    primary_model = models.CharField(
        max_length=100,
        default='nvidia/nemotron-3-ultra-550b-a55b:free',
        help_text="Primary OpenRouter model"
    )
    fallback_models = models.TextField(
        blank=True,
        help_text="Comma-separated fallback models"
    )

    # Persona/mode selection
    default_persona = models.CharField(
        max_length=50,
        default='normal',
        choices=[
            ('normal', 'Normal'),
            ('coding', 'Coding'),
            ('interview', 'Interview'),
            ('problem_solving', 'Problem Solving'),
            ('career_productivity', 'Career & Productivity'),
        ],
        help_text="Default AI persona"
    )

    # Memory settings
    memory_retention = models.IntegerField(
        default=30,
        help_text="Days to retain conversation memory"
    )

    # System control permissions
    can_control_volume = models.BooleanField(default=True)
    can_take_screenshots = models.BooleanField(default=True)
    can_launch_apps = models.BooleanField(default=True)
    can_control_power = models.BooleanField(default=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User AI Preference"
        verbose_name_plural = "User AI Preferences"

    def __str__(self):
        return f"AI Preferences for {self.user.username}"


class APIKey(models.Model):
    """Secure API key storage (never plain-text, always via env vars)."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='api_keys')

    openrouter_api_key = models.CharField(
        max_length=500,
        blank=True,
        help_text="OpenRouter API key (loaded from .env, never stored in DB permanently)"
    )
    huggingface_token = models.CharField(
        max_length=500,
        blank=True,
        help_text="Hugging Face token (loaded from .env)"
    )

    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "API Key"
        verbose_name_plural = "API Keys"

    def __str__(self):
        return f"API Key for {self.user.username} (active: {self.is_active})"
