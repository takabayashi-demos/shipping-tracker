"""Shipping tracker microservice."""
import os
import logging
import re
from datetime import datetime
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

shipments = []
shipment_counter = 0

# Security: Allowed carriers list
ALLOWED_CARRIERS = {'UPS', 'FedEx', 'USPS', 'DHL', 'Amazon Logistics', 'OnTrac'}

def validate_tracking_id(tracking_id):
    """Validate tracking ID format and length."""
    if not tracking_id or not isinstance(tracking_id, str):
        return False, "Tracking ID is required and must be a string"
    
    if len(tracking_id) > 50:
        return False, "Tracking ID exceeds maximum length of 50 characters"
    
    # Allow alphanumeric and common tracking ID characters
    if not re.match(r'^[A-Za-z0-9\-_]+$', tracking_id):
        return False, "Tracking ID contains invalid characters"
    
    return True, None

def validate_carrier(carrier):
    """Validate carrier name."""
    if not carrier or not isinstance(carrier, str):
        return False, "Carrier is required and must be a string"
    
    if carrier not in ALLOWED_CARRIERS:
        return False, f"Invalid carrier. Allowed carriers: {', '.join(sorted(ALLOWED_CARRIERS))}"
    
    return True, None

def validate_location(location):
    """Validate location string."""
    if not location:
        return True, None  # Optional field
    
    if not isinstance(location, str):
        return False, "Location must be a string"
    
    if len(location) > 200:
        return False, "Location exceeds maximum length of 200 characters"
    
    # Block HTML tags and common injection characters
    if re.search(r'[<>]', location):
        return False, "Location contains invalid characters"
    
    return True, None

def validate_estimated_delivery(date_str):
    """Validate estimated delivery date format."""
    if not date_str:
        return True, None  # Optional field
    
    if not isinstance(date_str, str):
        return False, "Estimated delivery must be a string"
    
    # Expect ISO 8601 format
    try:
        datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        return True, None
    except (ValueError, AttributeError):
        return False, "Estimated delivery must be in ISO 8601 format (YYYY-MM-DDTHH:MM:SS)"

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
        location = data.get('location', 'Unknown')
        estimated_delivery = data.get('estimatedDelivery')

        # Validate tracking ID
        valid, error = validate_tracking_id(tracking_id)
        if not valid:
            return jsonify({'error': error}), 400

        # Validate carrier
        valid, error = validate_carrier(carrier)
        if not valid:
            return jsonify({'error': error}), 400

        # Validate location
        valid, error = validate_location(location)
        if not valid:
            return jsonify({'error': error}), 400

        # Validate estimated delivery
        valid, error = validate_estimated_delivery(estimated_delivery)
        if not valid:
            return jsonify({'error': error}), 400

        global shipment_counter
        shipment_counter += 1

        shipment = {
            'id': f'ship-{shipment_counter}',
            'trackingId': tracking_id,
            'carrier': carrier,
            'status': 'in_transit',
            'location': location,
            'estimatedDelivery': estimated_delivery
        }

        shipments.append(shipment)
        logger.info(f'Created shipment {shipment["id"]} with tracking {tracking_id}')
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
