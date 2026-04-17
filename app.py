"""Shipping tracker microservice."""
import os
import logging
from flask import Flask, jsonify, request
from typing import Tuple, Optional, Dict, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Constants
DEFAULT_SHIPMENTS_LIMIT = 50
MAX_SHIPMENTS_LIMIT = 200

shipments = []
shipment_counter = 0

def validate_shipment_data(data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate shipment creation payload.
    
    Args:
        data: Request payload dictionary
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not data:
        return False, 'Request body is required'
    
    tracking_id = data.get('trackingId')
    carrier = data.get('carrier')
    
    if not tracking_id:
        return False, 'Missing required field: trackingId'
    
    if not carrier:
        return False, 'Missing required field: carrier'
    
    if not isinstance(tracking_id, str) or not tracking_id.strip():
        return False, 'trackingId must be a non-empty string'
    
    if not isinstance(carrier, str) or not carrier.strip():
        return False, 'carrier must be a non-empty string'
    
    return True, None

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'UP', 'service': 'shipping-tracker'})

@app.route('/api/v1/shipments', methods=['GET'])
def get_shipments():
    limit = min(int(request.args.get('limit', DEFAULT_SHIPMENTS_LIMIT)), MAX_SHIPMENTS_LIMIT)
    logger.info('Fetching shipments', extra={'limit': limit, 'total_shipments': len(shipments)})
    return jsonify({
        'shipments': shipments[-limit:],
        'total': len(shipments)
    })

@app.route('/api/v1/shipments', methods=['POST'])
def create_shipment():
    try:
        data = request.get_json() or {}
        
        is_valid, error_message = validate_shipment_data(data)
        if not is_valid:
            logger.warning('Invalid shipment data', extra={'error': error_message})
            return jsonify({'error': error_message}), 400

        global shipment_counter
        shipment_counter += 1

        shipment = {
            'id': f'ship-{shipment_counter}',
            'trackingId': data['trackingId'].strip(),
            'carrier': data['carrier'].strip(),
            'status': 'in_transit',
            'location': data.get('location', 'Unknown'),
            'estimatedDelivery': data.get('estimatedDelivery')
        }

        shipments.append(shipment)
        logger.info(
            'Shipment created',
            extra={
                'shipment_id': shipment['id'],
                'carrier': shipment['carrier'],
                'tracking_id': shipment['trackingId']
            }
        )
        return jsonify(shipment), 201
    except Exception as e:
        logger.error(f'Shipment creation error: {e}', exc_info=True)
        return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(Exception)
def handle_error(e):
    logger.error(f'Unhandled error: {e}', exc_info=True)
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
