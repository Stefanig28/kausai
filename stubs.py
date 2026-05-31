import random
import time


class TransientError(Exception):
    """A temporary failure. Retrying may succeed."""


class PermanentError(Exception):
    """A permanent failure. Retrying will never succeed."""


def extract_service(document_id: str, raw: dict) -> dict:
    """Safe to retry. Fails transiently ~30% of the time."""
    time.sleep(0.05)
    if random.random() < 0.30:
        raise TransientError(f"extract timed out for {document_id}")
    return {"document_id": document_id, "amount": raw.get("amount", 0), "fields": ["a", "b"]}


def deliver_service(document_id: str, payload: dict, idempotency_key: str) -> dict:
    """
    NOT safe to retry blindly. Fails transiently ~30% of the time.
    Accepts an idempotency_key — if you send the same key twice,
    the service returns the original result instead of creating a duplicate.
    Occasionally (~5%) raises PermanentError regardless of key.
    """
    time.sleep(0.05)
    if random.random() < 0.05:
        raise PermanentError(f"delivery rejected for {document_id}")
    if random.random() < 0.30:
        raise TransientError(f"delivery timed out for {document_id}")
    return {"delivered": True, "document_id": document_id, "idempotency_key": idempotency_key}