from django.db import models

from django.db import models
from django.contrib.auth.models import User


class SystemControlLog(models.Model):
    """Log of all system control actions."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='system_controls')
    
    action_type = models.CharField(max_length=50, choices=[
        ('volume_up', 'Volume Up'),
        ('volume_down', 'Volume Down'),
        ('volume_mute', 'Volume Mute'),
        ('screenshot', 'Screenshot'),
        ('open_app', 'Open Application'),
        ('open_folder', 'Open Folder'),
        ('shutdown', 'Shutdown'),
        ('restart', 'Restart'),
        ('sleep', 'Sleep'),
        ('hibernate', 'Hibernate'),
        ('lock', 'Lock'),
        ('sign_out', 'Sign Out'),
    ])
    
    action_success = models.BooleanField(default=True)
    action_details = models.JSONField(default=dict, blank=True)
    # e.g., app name, folder path, volume level
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "System Control Log"
        verbose_name_plural = "System Control Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action_type} - {'Success' if self.action_success else 'Failed'} by {self.user.username} at {self.created_at.strftime('%H:%M:%S')}"


class VolumeLevel(models.Model):
    """Track volume history."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='volume_history')
    
    volume_level = models.IntegerField(help_text="Volume percentage 0-100")
    
    # Timestamps
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Volume Level"
        verbose_name_plural = "Volume Levels"
        ordering = ['-recorded_at']

    def __str__(self):
        return f"Volume {self.volume_level}% at {self.recorded_at.strftime('%H:%M:%S')}"


class ScreenshotHistory(models.Model):
    """History of taken screenshots."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='screenshots')
    
    file_path = models.CharField(max_length=500)
    filename = models.CharField(max_length=200)
    
    # Timestamps
    taken_at = models.DateTimeField(auto_now_add=True)
    viewed = models.BooleanField(default=False, help_text="Whether the user has viewed this screenshot")
    
    # Metadata
    area_captured = models.JSONField(default=dict, blank=True, help_text="Coordinates of captured area")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Screenshot History"
        verbose_name_plural = "Screenshot History"
        ordering = ['-taken_at']

    def __str__(self):
        return f"Screenshot: {self.filename} at {self.taken_at.strftime('%H:%M:%S')}"
