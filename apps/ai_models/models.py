from django.db import models

from django.db import models


class AIModelConfiguration(models.Model):
    """Configuration for OpenRouter AI models."""
    name = models.CharField(max_length=100, unique=True)
    model_id = models.CharField(max_length=100, help_text="OpenRouter model identifier")
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Model capabilities
    supports_vision = models.BooleanField(default=False, help_text="Can process images")
    supports_streaming = models.BooleanField(default=True)
    max_tokens = models.IntegerField(default=2048)
    temperature = models.FloatField(default=0.7)
    
    # Pricing and availability
    is_free = models.BooleanField(default=True)
    cost_per_token = models.DecimalField(
        max_digits=10, 
        decimal_places=6, 
        null=True, 
        blank=True,
        help_text="Cost per token in USD (if not free)"
    )
    
    # Default system prompt
    default_system_prompt = models.TextField(
        blank=True,
        help_text="Default system prompt for this model"
    )
    
    # Activation status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Model Configuration"
        verbose_name_plural = "AI Model Configurations"
        ordering = ['name']

    def __str__(self):
        return f"{self.display_name} ({self.model_id})"


class ModelUsageStats(models.Model):
    """Track usage statistics for each AI model."""
    model = models.ForeignKey(AIModelConfiguration, on_delete=models.CASCADE)
    user = models.ForeignKey(
        'accounts.UserProfile', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Usage metrics
    total_requests = models.IntegerField(default=0)
    total_tokens_used = models.IntegerField(default=0)
    total_cost = models.DecimalField(
        max_digits=10, 
        decimal_places=6, 
        default=0
    )
    average_response_time = models.FloatField(default=0.0)
    
    # Time period
    date = models.DateField()
    
    class Meta:
        verbose_name = "Model Usage Stats"
        verbose_name_plural = "Model Usage Stats"
        unique_together = ['model', 'user', 'date']
        ordering = ['-date']

    def __str__(self):
        return f"{self.model} - {self.date}"


class PersonaConfiguration(models.Model):
    """Configuration for AI personas/system prompts."""
    name = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=100)
    system_prompt = models.TextField(
        help_text="The system prompt/instructions for this persona"
    )
    description = models.TextField(blank=True)
    
    # Activation status
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    # Usage tracking
    usage_count = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Persona Configuration"
        verbose_name_plural = "Persona Configurations"
        ordering = ['name']

    def __str__(self):
        return f"{self.display_name} ({self.name})"
