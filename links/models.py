
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class URL(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shortened_urls'
    )

    original_url = models.URLField()

    short_code = models.CharField(
        max_length=10,
        unique=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    clicks = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.short_code

    @property
    def is_expired(self):
        return (
            self.expires_at is not None
            and timezone.now() >= self.expires_at
        )

    @property
    def is_active(self):
        return not self.is_expired
