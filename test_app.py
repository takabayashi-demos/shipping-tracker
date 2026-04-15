"""Unit tests for shipping-tracker webhook handler."""
import pytest

from app import WebhookHandler


class TestWebhookHandler:
    def setup_method(self):
        self.handler = WebhookHandler()

    def test_process_valid_data(self):
        result = self.handler.process({"shipment_id": "WMT-12345"})
        assert result["status"] == "ok"
        assert result["data"]["processed"] is True
        assert result["data"]["component"] == "webhook"

    def test_process_empty_data_returns_error(self):
        result = self.handler.process({})
        assert result["status"] == "error"
        assert "Empty request data" in result["message"]

    def test_metrics_increment_on_request(self):
        self.handler.process({"event": "delivered"})
        self.handler.process({"event": "shipped"})
        assert self.handler.stats["requests"] == 2
        assert self.handler.stats["errors"] == 0

    def test_metrics_track_errors(self):
        self.handler.process({})
        assert self.handler.stats["errors"] == 1
        assert self.handler.stats["error_rate"] == 1.0

    def test_stats_avg_latency(self):
        self.handler.process({"event": "in_transit"})
        stats = self.handler.stats
        assert "avg_latency_ms" in stats
        assert stats["avg_latency_ms"] >= 0

    def test_custom_config(self):
        config = {"retry_count": 3, "timeout": 30}
        handler = WebhookHandler(config=config)
        assert handler.config == config

    def test_default_config(self):
        handler = WebhookHandler()
        assert handler.config == {}

    def test_cached_lookup_returns_none_for_missing_key(self):
        result = self.handler.get_cached("nonexistent")
        assert result is None
