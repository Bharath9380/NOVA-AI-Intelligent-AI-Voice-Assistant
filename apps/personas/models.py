from django.db import models

from django.db import models
from django.contrib.auth.models import User


class Persona(models.Model):
    """AI Persona configuration with system prompts."""
    name = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=100)
    system_prompt = models.TextField(
        help_text="The system prompt/instructions for this AI persona"
    )
    description = models.TextField(blank=True)
    
    # Persona categories
    categories = models.CharField(
        max_length=100,
        blank=True,
        help_text="Comma-separated categories (e.g., 'education, coding, creativity')"
    )
    
    # Activation status
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    # Usage tracking
    usage_count = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Persona"
        verbose_name_plural = "AI Personas"
        ordering = ['display_name']

    def __str__(self):
        return f"{self.display_name} ({self.name})"


class PersonaUsage(models.Model):
    """Track persona usage per user."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='persona_usage')
    persona = models.ForeignKey(Persona, on_delete=models.CASCADE)
    
    # Usage count
    times_used = models.IntegerField(default=0)
    
    # Last used
    last_used = models.DateTimeField(auto_now=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Persona Usage"
        verbose_name_plural = "Persona Usage"
        unique_together = ['user', 'persona']
        ordering = ['-last_used']

    def __str__(self):
        return f"{self.user.username} -> {self.persona.display_name}"


class PersonaPreference(models.Model):
    """User's preferred personas."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='persona_preferences')
    
    # Preferred personas (ordered by preference)
    primary_persona = models.ForeignKey(
        Persona, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='primary_for_users'
    )
    secondary_persona = models.ForeignKey(
        Persona, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='secondary_for_users'
    )
    tertiary_persona = models.ForeignKey(
        Persona, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='tertiary_for_users'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Persona Preference"
        verbose_name_plural = "Persona Preferences"

    def __str__(self):
        return f"{self.user.username}'s persona preferences"
