from django.db import models

from django.db import models
from django.contrib.auth.models import User
from apps.accounts.models import UserProfile


class Conversation(models.Model):
    """Conversation session between user and AI."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations', null=True, blank=True, help_text="User (nullable for anonymous sessions)")
    session_key = models.CharField(max_length=40, blank=True, null=True, help_text="Session key for anonymous users")
    title = models.CharField(max_length=200, default='New Conversation')
    ai_model = models.CharField(
        max_length=100,
        default='meta-llama/llama-3.2-3b-instruct',
        help_text="Model used for this conversation"
    )
    persona = models.CharField(
        max_length=50,
        default='normal',
        choices=[
            ('normal', 'Normal'),
            ('coding', 'Coding'),
            ('interview', 'Interview'),
            ('problem_solving', 'Problem Solving'),
            ('career_productivity', 'Career & Productivity'),
        ],
        help_text="AI persona for this conversation"
    )
    is_pinned = models.BooleanField(default=False, help_text="Pin conversation to top of list")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"
        ordering = ['-is_pinned', '-updated_at']
        app_label = 'conversations'

    def __str__(self):
        user_display = self.user.username if self.user else "Anonymous"
        return f"{self.title} ({user_display})"


class Message(models.Model):
    """Individual message in a conversation."""
    MESSAGE_TYPES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]

    conversation = models.ForeignKey(
        Conversation, 
        on_delete=models.CASCADE, 
        related_name='messages'
    )
    role = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    # For voice interactions
    audio_path = models.CharField(max_length=500, blank=True, null=True)
    # For image attachments
    image_path = models.CharField(max_length=500, blank=True, null=True)
    # For file attachments
    file_path = models.CharField(max_length=500, blank=True, null=True)
    # For tool use (screenshots, etc.)
    tool_name = models.CharField(max_length=50, blank=True, null=True)
    tool_data = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Message"
        verbose_name_plural = "Messages"
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.role}: {self.content[:50]}..." if len(self.content) > 50 else f"{self.role}: {self.content}"
