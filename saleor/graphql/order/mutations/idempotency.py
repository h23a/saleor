import hashlib
import json
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction

from ....order import models
from ....order.error_codes import OrderErrorCode


def payload_hash(payload: dict[str, Any]) -> str:
    normalized = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(normalized.encode()).hexdigest()


def start_operation(order, operation: str, key: str | None, payload: dict[str, Any]):
    if not key:
        return None
    record, created = models.OrderMutationOperation.objects.select_for_update().get_or_create(
        order_id=order.pk,
        operation=operation,
        idempotency_key=key,
        defaults={"payload_hash": payload_hash(payload)},
    )
    if not created and record.payload_hash != payload_hash(payload):
        raise ValidationError(
            {"idempotencyKey": ValidationError(
                "The idempotency key was already used with a different payload.",
                code=OrderErrorCode.INVALID.value,
            )}
        )
    return record if record.result_ids else None


def finish_operation(order, operation: str, key: str, result_ids):
    models.OrderMutationOperation.objects.filter(
        order_id=order.pk, operation=operation, idempotency_key=key
    ).update(result_ids=result_ids)


def run_operation(order, operation, key, payload, execute, replay):
    if not key:
        return execute()[0]
    with transaction.atomic():
        locked_order = models.Order.objects.select_for_update().get(pk=order.pk)
        record = start_operation(locked_order, operation, key, payload)
        if record is not None:
            return replay(record.result_ids)
        result, result_ids = execute()
        finish_operation(locked_order, operation, key, result_ids)
        return result
