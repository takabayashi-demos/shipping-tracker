"""Shipping tracker microservice."""
import os
import logging
import re
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

shipments = []
shipment_counter = 0

# Security: Whitelist of supported carriers
SUPPORTED_CARRIERS = {
    'fedex', 'ups', 'usps', 'dhl', 'amazon', 'ontrac'
}

# Security: Maximum field lengths
MAX_TRACKING_ID_LENGTH = 50
MAX_LOCATION_LENGTH = 200
MAX_ESTIMATED_DELIVERY_LENGTH = 30

def validate_tracking_id(tracking_id):
    """Validate tracking ID format and length."""
    if not tracking_id or not isinstance(tracking_id, str):
        return False, "trackingId must be a non-empty string"
    
    if len(tracking_id) > MAX_TRACKING_ID_LENGTH:
        return False, f"trackingId exceeds maximum length of {MAX_TRACKING_ID_LENGTH}"
    
    # Allow alphanumeric, hyphens, and underscores only
    if not re.match(r'^[a-zA-Z0-9_-]+$', tracking_id):
        return False, "trackingId contains invalid characters (allowed: letters, numbers, hyphens, underscores)"
    
    return True, None

def validate_carrier(carrier):
    """Validate carrier against whitelist."""
    if not carrier or not isinstance(carrier, str):
        return False, "carrier must be a non-empty string"
    
    carrier_lower = carrier.lower().strip()
    if carrier_lower not in SUPPORTED_CARRIERS:
        return False, f"carrier must be one of: {', '.join(sorted(SUPPORTED_CARRIERS))}"
    
    return True, None

def sanitize_string(value, max_length):
    """Sanitize and truncate string input."""
    if not isinstance(value, str):
        return str(value)[:max_length]
    return value.strip()[:max_length]

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'UP', 'service': 'shipping-tracker'})

@app.route('/api/v1/shipments', methods=['GET'])
def get_shipments():
    limit = min(int(request.args.get('limit', 50)), 200)
    return jsonify({
        'shipments': shipments[-limit:],
        'total': len(shipments)
    })

@app.route('/api/v1/shipments', methods=['POST'])
def create_shipment():
    try:
        data = request.get_json() or {}

        tracking_id = data.get('trackingId')
        carrier = data.get('carrier')

        # Validate tracking ID
        valid, error = validate_tracking_id(tracking_id)
        if not valid:
            return jsonify({'error': error}), 400

        # Validate carrier
        valid, error = validate_carrier(carrier)
        if not valid:
            return jsonify({'error': error}), 400

        global shipment_counter
        shipment_counter += 1

        # Sanitize optional fields
        location = sanitize_string(data.get('location', 'Unknown'), MAX_LOCATION_LENGTH)
        estimated_delivery = data.get('estimatedDelivery')
        if estimated_delivery:
            estimated_delivery = sanitize_string(estimated_delivery, MAX_ESTIMATED_DELIVERY_LENGTH)

        shipment = {
            'id': f'ship-{shipment_counter}',
            'trackingId': tracking_id,
            'carrier': carrier.lower().strip(),
            'status': 'in_transit',
            'location': location,
            'estimatedDelivery': estimated_delivery
        }

        shipments.append(shipment)
        return jsonify(shipment), 201
    except Exception as e:
        logger.error(f'Shipment creation error: {e}')
        return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(Exception)
def handle_error(e):
    logger.error(f'Unhandled error: {e}')
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
