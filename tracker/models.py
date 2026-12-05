from django.conf import settings
from django.db import models

STAGES = ['Applied', 'Screen', 'Interview', 'Offer', 'Hired', 'Rejected']

class Job(models.Model):
    title = models.CharField(max_length=120, unique=True)
    openings = models.PositiveIntegerField(default=1)
    def __str__(self): return self.title

class Candidate(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.SET_NULL)
    stage = models.CharField(max_length=20, choices=[(s, s) for s in STAGES], default='Applied')
    notice_days = models.PositiveIntegerField(null=True, blank=True, help_text='Days until they can join; blank = unknown')
    experience = models.FloatField(null=True, blank=True)
    notes = models.TextField(blank=True)
    class Meta: ordering = ['name']
    def save(self, *a, **k):
        self.email = self.email.strip().lower()
        super().save(*a, **k)
    def __str__(self): return self.name

class PolicyDoc(models.Model):
    name = models.CharField(max_length=200)
    text = models.TextField()

class Proposal(models.Model):
    """A change the assistant wants to make. Nothing is applied until the user approves."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE)
    kind = models.CharField(max_length=10)  # stage | notice | note
    value = models.TextField()
    label = models.CharField(max_length=200)
    before = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=12, default='pending')  # pending|approved|cancelled|blocked

class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    msg = models.CharField(max_length=300)
    via = models.CharField(max_length=30, default='ui')
    created = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['-id']
