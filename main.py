import argparse
import json
import os
from stubs import extract_service, deliver_service, TransientError, PermanentError

MAX_RETRIES = 3
IVA_RATE = 0.16
STATE_FILE = "states.json"


def enrich(payload: dict) -> dict:
    amount = payload.get("amount", 0)
    return {**payload, "iva": amount * IVA_RATE}


def load_state(document_id: str) -> dict:
    if not os.path.exists(STATE_FILE):
        return {"status": "NEW"}
    with open(STATE_FILE) as f:
        states = json.load(f)
    return states.get(document_id, {"status": "NEW"})


def save_state(document_id: str, status: str, payload: dict = None, idempotency_key: str = None, error: str = None):
    states = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            states = json.load(f)
    states[document_id] = {"status": status}
    if payload is not None:
        states[document_id]["payload"] = payload
    if idempotency_key is not None:
        states[document_id]["idempotency_key"] = idempotency_key
    if error is not None:
        states[document_id]["error"] = error
    with open(STATE_FILE, "w") as f:
        json.dump(states, f, indent=2)


def deliver(document_id: str, payload: dict, idempotency_key: str) -> dict:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return deliver_service(document_id, payload, idempotency_key)
        except TransientError as e:
            if attempt == MAX_RETRIES:
                raise
            print(f"Transient error (attempt {attempt}/{MAX_RETRIES}): {e}. Retrying...")
        except PermanentError:
            raise


def cmd_process(args):
    document_id = args.id
    idempotency_key = document_id

    state = load_state(document_id)
    status = state["status"]

    if status == "DELIVERED":
        print("Document already delivered.")
        return
    if status == "FAILED":
        print(f"Document previously failed permanently: {state.get('error', 'unknown')}")
        return

    try:
        if status == "EXTRACTED":
            payload = state["payload"]
            idempotency_key = state["idempotency_key"]
            print("Resuming from EXTRACTED state.")
        else:
            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    payload = extract_service(document_id, {})
                    break
                except TransientError as e:
                    if attempt == MAX_RETRIES:
                        raise
                    print(f"Transient error (attempt {attempt}/{MAX_RETRIES}): {e}. Retrying...")
            payload = enrich(payload)
            save_state(document_id, "EXTRACTED", payload, idempotency_key)

        deliver(document_id, payload, idempotency_key)
        save_state(document_id, "DELIVERED", payload, idempotency_key)

        print(f"File processed successfully: {document_id}")
        print(payload)


    except TransientError as e:
        print(f"FAILED: max retries reached — {e}")
        raise SystemExit(1)
    except PermanentError as e:
        save_state(document_id, "FAILED", error=str(e), idempotency_key=idempotency_key)
        print(f"FAILED: permanent error — {e}")
        raise SystemExit(1)


def cmd_status(args):
    document_id = args.id
    state = load_state(document_id)
    status = state["status"]

    print(f"Document : {document_id}")
    print(f"Status   : {status}")

    if status == "NEW":
        print("Step     : not started")
    elif status == "EXTRACTED":
        print("Step     : extract done, pending delivery")
        print(f"Payload  : {state.get('payload')}")
    elif status == "DELIVERED":
        print("Step     : completed successfully")
        print(f"Idem key : {state.get('idempotency_key')}")
    elif status == "FAILED":
        print("Step     : permanently failed")
        print(f"Reason   : {state.get('error', 'unknown')}")


BATCH_SIZE = 20
BATCH_ID_PREFIX = "doc"


def _make_batch_ids(n: int, prefix: str) -> list[str]:
    """Generate IDs that don't collide with existing ones in STATE_FILE."""
    existing = set()
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            existing = set(json.load(f).keys())

    ids = []
    candidate = 1
    while len(ids) < n:
        doc_id = f"{prefix}-{candidate}"
        if doc_id not in existing:
            ids.append(doc_id)
        candidate += 1

    return ids


def _process_one(document_id: str) -> str:
    """
    Run cmd_process for a single document and return its final status.
    Never raises — errors are caught and reflected in the returned status.
    """
    args = argparse.Namespace(id=document_id)
    try:
        cmd_process(args)
    except SystemExit:
        pass  
    return load_state(document_id)["status"]


def cmd_batch(args):
    n = args.count
    prefix = args.prefix
    ids = _make_batch_ids(n, prefix)

    print(f"{'='*50}")
    print(f"  Batch: {n} documents  |  prefix: {prefix}")
    print(f"{'='*50}\n")

    results: dict[str, str] = {}

    for i, doc_id in enumerate(ids, 1):
        print(f"[{i}/{n}] {doc_id}")
        print("-" * 40)
        status = _process_one(doc_id)
        results[doc_id] = status
        print()

    counts: dict[str, int] = {}
    for s in results.values():
        counts[s] = counts.get(s, 0) + 1

    print(f"\n{'='*50}")
    print("  BATCH SUMMARY")
    print(f"{'='*50}")
    print(f"  Total      : {n}")
    for status, count in sorted(counts.items()):
        bar = "█" * count
        print(f"  {status:<12}: {count:>3}  {bar}")
    print(f"{'='*50}\n")


def main():
    parser = argparse.ArgumentParser(description="Document processor")
    subparsers = parser.add_subparsers(dest="command", required=True)

    process_parser = subparsers.add_parser("process", help="Process a document")
    process_parser.add_argument("id", help="Document ID to process")
    process_parser.set_defaults(func=cmd_process)

    status_parser = subparsers.add_parser("status", help="Inspect the state of a document")
    status_parser.add_argument("id", help="Document ID to inspect")
    status_parser.set_defaults(func=cmd_status)

    batch_parser = subparsers.add_parser("batch", help="Process a batch of auto-generated documents")
    batch_parser.add_argument(
        "--count", "-n",
        type=int,
        default=BATCH_SIZE,
        help=f"Number of documents to process (default: {BATCH_SIZE})",
    )
    batch_parser.add_argument(
        "--prefix", "-p",
        default=BATCH_ID_PREFIX,
        help=f"ID prefix (default: '{BATCH_ID_PREFIX}')",
    )
    batch_parser.set_defaults(func=cmd_batch)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()