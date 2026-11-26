"""Idempotency and deduplication engine ensuring zero double-settlements on replay."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Set


class IdempotencyManager:
    """Tracks batch signatures and transaction hashes to guarantee replay safety."""

    def __init__(self):
        self._processed_batches: Set[str] = set()
        self._batch_results: Dict[str, Any] = {}

    def compute_batch_fingerprint(self, batch_id: str, items: list[dict[str, Any]]) -> str:
        serialized = json.dumps(items, sort_keys=True, default=str)
        content_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        return f"{batch_id}:{content_hash}"

    def is_processed(self, fingerprint: str) -> bool:
        return fingerprint in self._processed_batches

    def record_processed(self, fingerprint: str, result_summary: Any) -> None:
        self._processed_batches.add(fingerprint)
        self._batch_results[fingerprint] = result_summary

    def get_cached_result(self, fingerprint: str) -> Any:
        return self._batch_results.get(fingerprint)
