from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.utils.text import slugify


class TimestampedModel(models.Model):

    created_at = models.DateTimeField(auto_now_add=True,verbose_name=_('Created At'))
    updated_at = models.DateTimeField(auto_now=True,verbose_name=_('Updated At'))

    class Meta:
        abstract = True
        ordering = ['-created_at']

class SoftDeleteModel(TimestampedModel):
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        self.is_deleted=True
        self.deleted_at=timezone.now()
        self.save()

    def restore(self):
        self.is_deleted=False
        self.deleted_at=None
        self.save()

class ActiveModel(TimestampedModel):
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True

class NamedModel(models.Model):
    name = models.CharField(max_length=100,unique=True)
    description = models.TextField(blank=True, null=True)
    slug = models.SlugField(unique=True, null=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class AuditModel(TimestampedModel):
    created_at=models.CharField(max_length=100, blank=True, null=True)
    updated_at=models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        abstract = True