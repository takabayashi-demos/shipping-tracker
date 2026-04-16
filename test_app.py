"""Tests for shipping-tracker webhook handler."""
import gc
import weakref

from app import WebhookHandler


class TestGetCached:
    """Regression tests for get_cached — previously used @lru_cache."""

    def test_returns_none_for_missing_key(self):
        handler = WebhookHandler()
        assert handler.get_cached("nonexistent") is None

    def test_returns_value_after_cache_populated(self):
        handler = WebhookHandler()
        # First lookup returns None
        assert handler.get_cached("shipment-123") is None

        # Populate the underlying cache (e.g. from a webhook or DB fetch)
        handler._cache["shipment-123"] = {"carrier": "FedEx", "eta": "2026-04-16"}

        # Must reflect the update — the old @lru_cache would still return None
        result = handler.get_cached("shipment-123")
        assert result is not None
        assert result["carrier"] == "FedEx"

    def test_reflects_cache_updates(self):
        handler = WebhookHandler()
        handler._cache["key"] = {"version": 1}
        assert handler.get_cached("key")["version"] == 1

        handler._cache["key"] = {"version": 2}
        assert handler.get_cached("key")["version"] == 2

    def test_handler_can_be_garbage_collected(self):
        handler = WebhookHandler()
        ref = weakref.ref(handler)
        del handler
        gc.collect()
        assert ref() is None, "WebhookHandler instance was not garbage collected"


class TestProcess:
    def test_successful_processing(self):
        handler = WebhookHandler()
        result = handler.process({"event": "shipment.updated"})
        assert result["status"] == "ok"
        assert result["data"]["processed"] is True

    def test_empty_data_returns_error(self):
        handler = WebhookHandler()
        result = handler.process({})
        assert result["status"] == "error"
        assert "Empty request data" in result["message"]

    def test_metrics_increment_on_success(self):
        handler = WebhookHandler()
        handler.process({"event": "test"})
        assert handler.stats["requests"] == 1
        assert handler.stats["errors"] == 0

    def test_metrics_increment_on_error(self):
        handler = WebhookHandler()
        handler.process({})
        assert handler.stats["requests"] == 1
        assert handler.stats["errors"] == 1
        assert handler.stats["error_rate"] == 1.0
