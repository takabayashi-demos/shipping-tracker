"""Unit tests for WebhookHandler in shipping-tracker."""
import time
from unittest.mock import patch

import pytest

from app import WebhookHandler


class TestWebhookHandlerInit:
    """Tests for WebhookHandler initialization."""

    def test_default_config(self):
        handler = WebhookHandler()
        assert handler.config == {}

    def test_custom_config(self):
        cfg = {"retry_limit": 3, "timeout": 30}
        handler = WebhookHandler(config=cfg)
        assert handler.config == cfg
        assert handler.config["retry_limit"] == 3

    def test_none_config_defaults_to_empty_dict(self):
        handler = WebhookHandler(config=None)
        assert handler.config == {}

    def test_initial_metrics_are_zeroed(self):
        handler = WebhookHandler()
        assert handler._metrics["requests"] == 0
        assert handler._metrics["errors"] == 0
        assert handler._metrics["latency_sum"] == 0


class TestWebhookHandlerProcess:
    """Tests for the process() method."""

    def test_process_valid_data_returns_ok(self):
        handler = WebhookHandler()
        result = handler.process({"event": "shipment.delivered", "tracking_id": "1Z999"})
        assert result["status"] == "ok"
        assert result["data"]["processed"] is True
        assert result["data"]["component"] == "webhook"

    def test_process_empty_dict_returns_error(self):
        handler = WebhookHandler()
        result = handler.process({})
        assert result["status"] == "error"
        assert "Empty request data" in result["message"]

    def test_process_increments_request_count(self):
        handler = WebhookHandler()
        handler.process({"event": "shipment.created"})
        handler.process({"event": "shipment.updated"})
        assert handler._metrics["requests"] == 2

    def test_process_error_increments_error_count(self):
        handler = WebhookHandler()
        handler.process({})
        handler.process({})
        assert handler._metrics["errors"] == 2

    def test_process_tracks_latency(self):
        handler = WebhookHandler()
        handler.process({"event": "shipment.created"})
        assert handler._metrics["latency_sum"] > 0

    def test_process_latency_tracked_on_error(self):
        handler = WebhookHandler()
        handler.process({})
        assert handler._metrics["latency_sum"] > 0

    def test_process_with_unexpected_exception(self):
        handler = WebhookHandler()
        with patch.object(handler, "_execute", side_effect=RuntimeError("carrier API down")):
            result = handler.process({"event": "shipment.created"})
        assert result["status"] == "error"
        assert "carrier API down" in result["message"]
        assert handler._metrics["errors"] == 1


class TestWebhookHandlerExecute:
    """Tests for the internal _execute() method."""

    def test_execute_with_valid_data(self):
        handler = WebhookHandler()
        result = handler._execute({"tracking_id": "1Z999"})
        assert result == {"processed": True, "component": "webhook"}

    def test_execute_raises_on_empty_data(self):
        handler = WebhookHandler()
        with pytest.raises(ValueError, match="Empty request data"):
            handler._execute({})

    def test_execute_raises_on_none(self):
        handler = WebhookHandler()
        with pytest.raises(ValueError, match="Empty request data"):
            handler._execute(None)


class TestWebhookHandlerStats:
    """Tests for the stats property."""

    def test_stats_initial_state(self):
        handler = WebhookHandler()
        stats = handler.stats
        assert stats["requests"] == 0
        assert stats["errors"] == 0
        assert stats["avg_latency_ms"] == 0.0
        assert stats["error_rate"] == 0.0

    def test_stats_after_successful_requests(self):
        handler = WebhookHandler()
        handler.process({"event": "a"})
        handler.process({"event": "b"})
        stats = handler.stats
        assert stats["requests"] == 2
        assert stats["errors"] == 0
        assert stats["error_rate"] == 0.0
        assert stats["avg_latency_ms"] > 0

    def test_stats_error_rate_calculation(self):
        handler = WebhookHandler()
        handler.process({"event": "ok"})  # success
        handler.process({})               # error
        handler.process({})               # error
        stats = handler.stats
        assert stats["requests"] == 3
        assert stats["errors"] == 2
        assert abs(stats["error_rate"] - 2 / 3) < 1e-9

    def test_stats_avg_latency_is_rounded(self):
        handler = WebhookHandler()
        handler.process({"event": "test"})
        stats = handler.stats
        # avg_latency_ms should be rounded to 2 decimal places
        latency_str = str(stats["avg_latency_ms"])
        if "." in latency_str:
            decimals = len(latency_str.split(".")[1])
            assert decimals <= 2


class TestWebhookHandlerCaching:
    """Tests for the get_cached() method."""

    def test_get_cached_returns_none_for_missing_key(self):
        handler = WebhookHandler()
        assert handler.get_cached("nonexistent") is None

    def test_get_cached_returns_value_after_manual_insert(self):
        handler = WebhookHandler()
        handler._cache["carrier:ups"] = {"name": "UPS", "active": True}
        # Clear lru_cache to pick up the new entry
        handler.get_cached.cache_clear()
        result = handler.get_cached("carrier:ups")
        assert result == {"name": "UPS", "active": True}

    def test_get_cached_lru_cache_returns_stale_after_mutation(self):
        handler = WebhookHandler()
        handler._cache["key"] = {"version": 1}
        handler.get_cached.cache_clear()
        first = handler.get_cached("key")
        assert first == {"version": 1}

        # Mutate underlying cache; lru_cache still returns old value
        handler._cache["key"] = {"version": 2}
        stale = handler.get_cached("key")
        assert stale == {"version": 1}  # cached, not updated
