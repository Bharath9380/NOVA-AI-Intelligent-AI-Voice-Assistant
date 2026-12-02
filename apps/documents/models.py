from django.db import models

from django.db import models
from django.contrib.auth.models import User


class UploadedDocument(models.Model):
    """Track uploaded documents for analysis."""
    DOCUMENT_TYPES = [
        ('txt', 'Text File'),
        ('pdf', 'PDF'),
        ('doc', 'Word Document'),
        ('docx', 'Word Document'),
        ('csv', 'CSV File'),
        ('json', 'JSON File'),
        ('py', 'Python Script'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_documents')
    
    # File information
    filename = models.CharField(max_length=200)
    original_name = models.CharField(max_length=200)
    file_type = models.CharField(max_length=10, choices=DOCUMENT_TYPES)
    file_size = models.IntegerField(help_text="File size in bytes")
    file_path = models.CharField(max_length=500)
    
    # Document metadata
    text_content = models.TextField(blank=True, help_text="Extracted text content")
    word_count = models.IntegerField(default=0)
    char_count = models.IntegerField(default=0)
    
    # Analysis results
    summary = models.TextField(blank=True, help_text="AI-generated summary")
    key_topics = models.TextField(
        blank=True, 
        help_text="Comma-separated list of key topics identified"
    )
    sentiment_score = models.FloatField(
        null=True, 
        blank=True,
        help_text="Sentiment analysis score (-1 to 1)"
    )
    
    # Metadata
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    times_analyzed = models.IntegerField(default=0)
    
    # Access control
    is_public = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Uploaded Document"
        verbose_name_plural = "Uploaded Documents"
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.filename} ({self.user.username})"


class DocumentAnalysis(models.Model):
    """Track document analysis sessions."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='document_analyses')
    
    document = models.ForeignKey(
        UploadedDocument, 
        on_delete=models.CASCADE, 
        related_name='analyses'
    )
    
    # Analysis type
    analysis_type = models.CharField(
        max_length=50,
        choices=[
            ('summary', 'Summary'),
            ('key_topics', 'Key Topics'),
            ('sentiment', 'Sentiment Analysis'),
            ('data_insights', 'Data Insights'),
            ('full_analysis', 'Full Analysis'),
        ]
    )
    
    # Results
    analysis_results = models.TextField(blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Document Analysis"
        verbose_name_plural = "Document Analyses"
        ordering = ['-generated_at']

    def __str__(self):
        return f"Analysis ({self.analysis_type}) for {self.document.filename}"


class DocumentShare(models.Model):
    """Track document sharing."""
    DOCUMENT_SHARE_TYPES = [
        ('link', 'Share Link'),
        ('export', 'Export File'),
        ('collaborate', 'Collaborate'),
    ]
    
    document = models.ForeignKey(
        UploadedDocument, 
        on_delete=models.CASCADE, 
        related_name='shares'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shared_documents')
    
    # Share details
    share_type = models.CharField(max_length=20, choices=DOCUMENT_SHARE_TYPES)
    shared_with_user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='received_shares'
    )
    share_token = models.CharField(max_length=100, unique=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    # Usage
    times_accessed = models.IntegerField(default=0)
    last_accessed = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Document Share"
        verbose_name_plural = "Document Shares"
        ordering = ['-created_at']

    def __str__(self):
        return f"Share of {self.document.filename} with {self.user.username}"
