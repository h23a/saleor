import graphene
from django.core.exceptions import ValidationError

from ....core.tracing import traced_atomic_transaction
from ...core import ResolveInfo
from ...core.scalars import DateTime
from ...core.types import MetadataError, NonNullList
from ..inputs import ExpectedPrivateMetadataInput
from ..permissions import PRIVATE_META_PERMISSION_MAP
from .base import BaseMetadataMutation
from .utils import delete_private_metadata_keys, get_valid_metadata_instance


class DeletePrivateMetadata(BaseMetadataMutation):
    class Meta:
        description = (
            "Delete object's private metadata. To use it, you need to be an "
            "authenticated staff user or an app and have access to the modified object."
        )
        permission_map = PRIVATE_META_PERMISSION_MAP
        error_type_class = MetadataError
        error_type_field = "metadata_errors"

    class Arguments:
        id = graphene.ID(
            description="ID or token (for Order and Checkout) of an object to update.",
            required=True,
        )
        keys = NonNullList(
            graphene.String,
            description="Metadata keys to delete.",
            required=True,
        )
        expected_private_metadata = NonNullList(ExpectedPrivateMetadataInput)
        expected_updated_at = DateTime()

    @classmethod
    def perform_mutation(cls, _root, info: ResolveInfo, /, **data):
        id = data["id"]
        keys = data["keys"]
        instance = cls.get_instance(info, id=id)

        if instance:
            with traced_atomic_transaction():
                instance = instance._meta.model.objects.select_for_update().get(pk=instance.pk)
                meta_instance = get_valid_metadata_instance(instance)
                expected = data.get("expected_private_metadata")
                expected_updated_at = data.get("expected_updated_at")
                if expected is not None:
                    if any(meta_instance.private_metadata.get(item.key) != item.value for item in expected):
                        raise ValidationError({"expected_private_metadata": ValidationError(
                            "Private metadata changed before this mutation.", code="invalid"
                        )})
                if expected_updated_at is not None and instance.updated_at != expected_updated_at:
                    raise ValidationError({"expected_updated_at": ValidationError(
                        "Object changed before this mutation.", code="invalid"
                    )})
                delete_private_metadata_keys(meta_instance, keys)
        return cls.success_response(instance)
