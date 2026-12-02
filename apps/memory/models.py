from django.db import models

from django.db import models
from django.contrib.auth.models import User
from apps.conversations.models import Conversation, Message


class ConversationMemory(models.Model):
    """Persistent conversation memory storage."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memories')
    conversation = models.ForeignKey(
        Conversation, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='memory_entries'
    )
    
    # Memory content - key-value pairs for important information
    key = models.CharField(max_length=100)
    value = models.TextField()
    
    # Importance and recency
    importance = models.IntegerField(default=5, help_text="1-10 scale, 10 being most important")
    last_accessed = models.DateTimeField(auto_now=True)
    times_accessed = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Conversation Memory"
        verbose_name_plural = "Conversation Memories"
        unique_together = ['user', 'key', 'conversation']
        ordering = ['-importance', '-last_accessed']

    def __str__(self):
        return f"{self.key}: {self.value[:50]}..."


class MemorySession(models.Model):
    """Track memory sessions for context preservation."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memory_sessions')
    session_id = models.CharField(max_length=100, unique=True)
    
    # Session context
    context_summary = models.TextField(
        blank=True,
        help_text="Summary of current conversation context"
    )
    important_topics = models.TextField(
        blank=True,
        help_text="Comma-separated list of important topics discussed"
    )
    user_preferences_snapshot = models.TextField(
        blank=True,
        help_text="Snapshot of user preferences at this session start"
    )
    
    # Session status
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(
        null=True, 
        blank=True,
        help_text="When this memory session expires"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Memory Session"
        verbose_name_plural = "Memory Sessions"
        ordering = ['-updated_at']

    def __str__(self):
        return f"Memory Session {self.session_id[:8]}... for {self.user.username}"


class MemoryExport(models.Model):
    """Track exported conversation data."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memory_exports')
    
    # Export details
    format_type = models.CharField(
        max_length=20,
        choices=[('json', 'JSON'), ('txt', 'Text'), ('csv', 'CSV')]
    )
    file_path = models.CharField(max_length=500)
    record_count = models.IntegerField(default=0)
    
    # Export status
    is_completed = models.BooleanField(default=False)
    export_date = models.DateTimeField(auto_now_add=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Memory Export"
        verbose_name_plural = "Memory Exports"
        ordering = ['-export_date']

    def __str__(self):
        return f"Memory Export ({self.format_type}) for {self.user.username}"
