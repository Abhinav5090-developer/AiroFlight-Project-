from django.db import models


class Airport(models.Model):
    
    objects = models.Manager()

    airport_name = models.CharField(max_length=150)

    airport_code = models.CharField(
        max_length=3,
        unique=True
    )

    city = models.CharField(max_length=100)

    country = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)

    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.airport_name} ({self.airport_code})"