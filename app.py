"""Shipping Tracker - Walmart Platform
Shipment tracking and delivery status service.

INTENTIONAL ISSUES (for demo):
- Leaks internal carrier API keys (vulnerability)
- Incorrect timezone handling (bug)
- Blocking I/O on carrier status checks (latency)
"""
from flask import Flask, request, jsonify
import os, time, random, logging
from datetime import datetime, timedelta

app = Flask(__name__)
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("shipping-tracker")

# ❌ VULNERABILITY: Hardcoded carrier API keys
CARRIER_KEYS = {
    "ups": "ups_api_key_1A2B3C4D5E6F",
    "fedex": "fedex_prod_key_X9Y8Z7W6V5",
    "usps": "usps_web_tools_userid_walmart_prod",
}

shipments = {
    "SHP-001": {"id": "SHP-001", "order_id": "WMT-000001", "carrier": "ups", "tracking": "1Z999AA10123456784", "status": "in_transit", "origin": "Bentonville, AR", "destination": "Dallas, TX", "eta": "2024-12-20T14:00:00Z"},
    "SHP-002": {"id": "SHP-002", "order_id": "WMT-000002", "carrier": "fedex", "tracking": "794644790200", "status": "delivered", "origin": "Phoenix, AZ", "destination": "Seattle, WA", "eta": "2024-12-18T09:00:00Z"},
    "SHP-003": {"id": "SHP-003", "order_id": "WMT-000003", "carrier": "usps", "tracking": "9400111899223033005", "status": "out_for_delivery", "origin": "Memphis, TN", "destination": "Chicago, IL", "eta": "2024-12-19T16:00:00Z"},
    "SHP-004": {"id": "SHP-004", "order_id": "WMT-000004", "carrier": "ups", "tracking": "1Z999AA10123456785", "status": "processing", "origin": "Ontario, CA", "destination": "Miami, FL", "eta": "2024-12-22T11:00:00Z"},
}

@app.route("/health")
def health():
    return jsonify({"status": "UP", "service": "shipping-tracker", "version": "1.4.2"})

@app.route("/ready")
def ready():
    return jsonify({"status": "READY"})

@app.route("/api/v1/shipments/<shipment_id>")
def get_shipment(shipment_id):
    shipment = shipments.get(shipment_id)
    if not shipment:
        return jsonify({"error": "Shipment not found"}), 404

    # ❌ LATENCY: Blocking call to carrier API
    time.sleep(random.uniform(0.5, 1.5))

    return jsonify(shipment)

@app.route("/api/v1/shipments/track/<tracking_number>")
def track(tracking_number):
    # ❌ LATENCY: Sequential carrier API calls instead of parallel
    for carrier, key in CARRIER_KEYS.items():
        # Simulate calling each carrier API
        time.sleep(random.uniform(0.3, 0.7))
        logger.debug(f"Checking {carrier} with key {key} for {tracking_number}")

    # Find matching shipment
    for s in shipments.values():
        if s["tracking"] == tracking_number:
            events = [
                {"timestamp": "2024-12-17T08:00:00", "location": s["origin"], "status": "Package picked up"},
                {"timestamp": "2024-12-17T22:00:00", "location": "Memphis, TN", "status": "In transit - sorting facility"},
                {"timestamp": "2024-12-18T14:00:00", "location": "Dallas, TX", "status": "In transit - local hub"},
                # ❌ BUG: Timestamps not in UTC - timezone handling broken
                {"timestamp": "2024-12-19T09:00:00", "location": s["destination"], "status": "Out for delivery"},
            ]
            return jsonify({"shipment": s, "events": events})

    return jsonify({"error": "Tracking number not found"}), 404

@app.route("/api/v1/shipments")
def list_shipments():
    order_id = request.args.get("order_id")
    if order_id:
        filtered = [s for s in shipments.values() if s["order_id"] == order_id]
        return jsonify({"shipments": filtered, "total": len(filtered)})
    return jsonify({"shipments": list(shipments.values()), "total": len(shipments)})

# ❌ VULNERABILITY: Exposes carrier API keys
@app.route("/api/v1/carriers/config")
def carrier_config():
    return jsonify({"carriers": CARRIER_KEYS})

@app.route("/metrics")
def metrics():
    status_counts = {}
    for s in shipments.values():
        status_counts[s["status"]] = status_counts.get(s["status"], 0) + 1
    lines = ["# HELP shipping_service_up Service health", "# TYPE shipping_service_up gauge", "shipping_service_up 1"]
    for status, count in status_counts.items():
        lines.append(f'shipping_status{{status="{status}"}} {count}')
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
# UTC normalization
# Multi-carrier view
# Env var config
# ETA prediction
# Async carrier calls
# Photo proof upload
# Timeout handling
# Delay alerts


# --- feat: implement pickup scheduling handler ---
"""Module for pickup scheduling in shipping-tracker."""
import logging
import time
from functools import lru_cache
from typing import Optional, Dict, List

logger = logging.getLogger("shipping-tracker.tracker")
