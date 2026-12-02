from django.db import models

from django.db import models
from django.contrib.auth.models import User


class AppSettings(models.Model):
    """Application settings for NOVA AI."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='app_settings')
    
    # General settings
    auto_start_listening = models.BooleanField(default=False)
    auto_response_voice = models.BooleanField(default=False)
    confirm_before_power_actions = models.BooleanField(default=True)
    
    # Voice settings
    default_voice_id = models.IntegerField(default=1, help_text="0 = Male, 1 = Female")
    default_voice_rate = models.IntegerField(default=175)
    default_voice_volume = models.IntegerField(default=100)
    
    # AI settings
    default_ai_model = models.CharField(
        max_length=100,
        default='mistralai/mistral-7b-instruct:free',
        help_text="Default OpenRouter model for chats"
    )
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
    memory_retention_days = models.IntegerField(default=30)
    auto_save_conversations = models.BooleanField(default=True)
    
    # Security settings
    require_authentication_for_system_controls = models.BooleanField(default=True)
    enable_two_factor = models.BooleanField(default=False)
    
    # UI settings
    theme = models.CharField(max_length=10, default='dark', choices=[
        ('dark', 'Dark'),
        ('light', 'Light'),
    ])
    show_sidebar_by_default = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Application Settings"
        verbose_name_plural = "Application Settings"

    def __str__(self):
        return f"Settings for {self.user.username}"


class NotificationPreference(models.Model):
    """User notification preferences."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences')
    
    # Email notifications
    email_notifications = models.BooleanField(default=False)
    new_message_notifications = models.BooleanField(default=True)
    weekly_summary_notifications = models.BooleanField(default=False)
    
    # In-app notifications
    new_conversation_notifications = models.BooleanField(default=True)
    system_alerts = models.BooleanField(default=True)
    voice_activity_summary = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Notification Preference"
        verbose_name_plural = "Notification Preferences"

    def __str__(self):
        return f"Notification preferences for {self.user.username}"


class IntegrationSetting(models.Model):
    """Track integrated service settings."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='integrations')
    
    # OpenRouter
    openrouter_configured = models.BooleanField(default=False)
    openrouter_model_preference = models.CharField(
        max_length=100,
        blank=True,
        help_text="Preferred model name"
    )
    
    # Hugging Face
    huggingface_configured = models.BooleanField(default=False)
    
    # Voice services
    tts_engine_preference = models.CharField(
        max_length=20,
        default='edge_tts',
        choices=[('edge_tts', 'Edge-TTS'), ('pyttsx3', 'pyttsx3')]
    )
    
    # System control permissions
    volume_control_granted = models.BooleanField(default=False)
    screenshot_control_granted = models.BooleanField(default=False)
    app_launch_control_granted = models.BooleanField(default=False)
    power_control_granted = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Integration Setting"
        verbose_name_plural = "Integration Settings"

    def __str__(self):
        return f"Integrations for {self.user.username}"
