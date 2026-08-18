from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Document, AuditLog

@receiver(post_save, sender=Document)
def document_post_save(
    sender,
    instance,
    created,
    **kwargs
):
    is_new_document = (
        created or instance._state.adding
    )

    action = (
        "created"
        if is_new_document
        else "updated"
    )

    AuditLog.objects.create(
        actor=instance.created_by,
        action=action,
        model_name="Document",
        object_id=instance.id,
    )