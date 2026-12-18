from django.db import models

class AIConfiguration(models.Model):
    provider = models.CharField(max_length=12, choices=[('gemini','Gemini'),('ollama','Ollama'),('disabled','Disabled')], default='disabled')
    gemini_model = models.CharField(max_length=100, blank=True)
    instructions = models.TextField(blank=True, default='Answer using approved knowledge only. Do not invent facts.')

class KnowledgeDocument(models.Model):
    title = models.CharField(max_length=200)
    scope = models.CharField(max_length=10, choices=[('public','Public'),('private','Private')], default='private')
    text = models.TextField()
    enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class KnowledgeChunk(models.Model):
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name='chunks')
    position = models.PositiveIntegerField()
    text = models.TextField()
    embedding = models.JSONField()
    index_key = models.CharField(max_length=200)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['document','position','index_key'], name='unique_knowledge_chunk')]
