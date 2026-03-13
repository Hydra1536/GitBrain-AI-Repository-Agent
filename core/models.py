from django.db import models
from django.contrib.auth.models import User
from pgvector.django import VectorField

class Repository(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    github_url = models.URLField()
    cloned_path = models.TextField()
    indexed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("indexing", "Indexing"),
        ("ready", "Ready"),
        ("failed", "Failed"),
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )
    def __str__(self):
        return self.name
    


class DocumentChunk(models.Model):
    repository = models.ForeignKey("Repository", on_delete=models.CASCADE)
    file_path = models.TextField()
    content = models.TextField()
    embedding = VectorField(dimensions=384)
    

class ChatSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    repository = models.ForeignKey("Repository", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class Message(models.Model):

    ROLE_CHOICES = (
        ("user", "User"),
        ("assistant", "Assistant"),
    )

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)