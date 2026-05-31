import argparse
import json
import pytest
from unittest.mock import patch, call

import main
from stubs import TransientError, PermanentError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_batch_args(count=3, prefix="doc"):
    return argparse.Namespace(count=count, prefix=prefix, func=main.cmd_batch)


def run_batch(tmp_path, count=3, prefix="doc", extract_side_effect=None, deliver_side_effect=None):
    """
    Run cmd_batch with mocked services under a tmp STATE_FILE.
    Returns the states dict written to disk.
    """
    state_file = str(tmp_path / "states.json")

    default_payload = {"document_id": "x", "amount": 100, "fields": ["a", "b"]}
    default_result  = {"delivered": True}

    with patch.object(main, "STATE_FILE", state_file), \
         patch("main.extract_service", return_value=default_payload) as mock_extract, \
         patch("main.deliver_service", return_value=default_result) as mock_deliver:

        if extract_side_effect is not None:
            mock_extract.side_effect = extract_side_effect
        if deliver_side_effect is not None:
            mock_deliver.side_effect = deliver_side_effect

        main.cmd_batch(make_batch_args(count=count, prefix=prefix))

    with open(state_file) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# ID generation
# ---------------------------------------------------------------------------

class TestMakeBatchIds:
    def test_count_and_prefix(self):
        ids = main._make_batch_ids(5, "doc")
        assert len(ids) == 5
        assert all(i.startswith("doc-") for i in ids)

    def test_custom_prefix(self):
        ids = main._make_batch_ids(3, "factura")
        assert ids[0] == "factura-1"


# ---------------------------------------------------------------------------
# Batch — happy path
# ---------------------------------------------------------------------------

class TestBatchHappyPath:
    def test_all_delivered(self, tmp_path):
        states = run_batch(tmp_path, count=3)
        for doc_id, state in states.items():
            assert state["status"] == "DELIVERED", f"{doc_id} should be DELIVERED"

    def test_correct_number_of_documents(self, tmp_path):
        states = run_batch(tmp_path, count=5)
        assert len(states) == 5

    def test_ids_match_prefix(self, tmp_path):
        states = run_batch(tmp_path, count=3, prefix="inv")
        assert all(k.startswith("inv-") for k in states)


# ---------------------------------------------------------------------------
# Batch — permanent failure on one document
# ---------------------------------------------------------------------------

class TestBatchPermanentFailure:
    def test_failed_doc_is_marked_failed(self, tmp_path):
        # Second document always hits PermanentError on deliver
        call_count = {"n": 0}

        def deliver_side_effect(doc_id, payload, idem_key):
            call_count["n"] += 1
            if call_count["n"] == 2:
                raise PermanentError("rejected")
            return {"delivered": True}

        states = run_batch(tmp_path, count=3, deliver_side_effect=deliver_side_effect)

        failed = [k for k, v in states.items() if v["status"] == "FAILED"]
        delivered = [k for k, v in states.items() if v["status"] == "DELIVERED"]

        assert len(failed) == 1
        assert len(delivered) == 2

    def test_batch_continues_after_permanent_failure(self, tmp_path):
        """A failure on doc N must not abort docs N+1, N+2…"""
        def deliver_side_effect(doc_id, payload, idem_key):
            if doc_id.endswith("-1"):
                raise PermanentError("first doc fails")
            return {"delivered": True}

        states = run_batch(tmp_path, count=3, deliver_side_effect=deliver_side_effect)
        assert states[list(states.keys())[-1]]["status"] == "DELIVERED"


# ---------------------------------------------------------------------------
# Batch — transient failure exhausts retries
# ---------------------------------------------------------------------------

class TestBatchTransientExhaustion:
    def test_transient_exhaustion_does_not_abort_batch(self, tmp_path):
        """If one doc exhausts MAX_RETRIES on extract, the rest still run."""
        call_count = {"n": 0}

        def extract_side_effect(doc_id, raw):
            call_count["n"] += 1
            if doc_id.endswith("-1"):
                raise TransientError("always times out")
            return {"document_id": doc_id, "amount": 0, "fields": []}

        states = run_batch(tmp_path, count=3, extract_side_effect=extract_side_effect)

        remaining = {k: v for k, v in states.items() if not k.endswith("-01")}
        assert all(v["status"] == "DELIVERED" for v in remaining.values())

    def test_transient_exhaustion_is_not_saved_as_failed(self, tmp_path):
        """
        TransientError exhaustion leaves the doc in a non-DELIVERED state
        but does NOT save it as FAILED (that's reserved for PermanentError).
        """
        def extract_side_effect(doc_id, raw):
            raise TransientError("always")

        state_file = str(tmp_path / "states.json")
        with patch.object(main, "STATE_FILE", state_file), \
             patch("main.extract_service", side_effect=extract_side_effect):
            main.cmd_batch(make_batch_args(count=1, prefix="doc"))

        # TransientError exhaustion never calls save_state, so the doc stays NEW
        with patch.object(main, "STATE_FILE", state_file):
            status = main.load_state("doc-1")["status"]
        assert status != "DELIVERED"
        assert status != "FAILED"


# ---------------------------------------------------------------------------
# Batch — skips already-delivered documents
# ---------------------------------------------------------------------------

class TestBatchSkipsDelivered:
    def test_already_delivered_doc_is_not_reprocessed(self, tmp_path):
        state_file = str(tmp_path / "states.json")

        # Pre-seed doc-1 as DELIVERED — _make_batch_ids will skip it and generate doc-2
        pre = {"doc-1": {"status": "DELIVERED", "idempotency_key": "doc-1"}}
        with open(state_file, "w") as f:
            json.dump(pre, f)

        with patch.object(main, "STATE_FILE", state_file), \
             patch("main.extract_service") as mock_extract, \
             patch("main.deliver_service", return_value={"delivered": True}):

            mock_extract.return_value = {"document_id": "doc-2", "amount": 0, "fields": []}
            main.cmd_batch(make_batch_args(count=1, prefix="doc"))

        # doc-1 must remain untouched
        with open(state_file) as f:
            states = json.load(f)
        assert states["doc-1"]["status"] == "DELIVERED"