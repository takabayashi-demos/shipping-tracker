"""Shipping tracker microservice."""
import os
import logging
from collections import deque
from flask import Flask, jsonify, request
from flask_caching import Cache
from flask_compress import Compress

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configure caching
app.config['CACHE_TYPE'] = 'simple'
app.config['CACHE_DEFAULT_TIMEOUT'] = 300
cache = Cache(app)

# Enable gzip compression
Compress(app)

# Use deque for O(1) append operations
shipments = deque(maxlen=10000)
shipment_counter = 0

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'UP', 'service': 'shipping-tracker'})

@app.route('/api/v1/shipments', methods=['GET'])
@cache.cached(timeout=300, query_string=True)
def get_shipments():
    limit = min(int(request.args.get('limit', 50)), 200)
    shipments_list = list(shipments)
    return jsonify({
        'shipments': shipments_list[-limit:],
        'total': len(shipments_list)
    })

@app.route('/api/v1/shipments', methods=['POST'])
def create_shipment():
    try:
        data = request.get_json() or {}

        tracking_id = data.get('trackingId')
        carrier = data.get('carrier')

        if not tracking_id or not carrier:
            return jsonify({'error': 'Missing required fields: trackingId, carrier'}), 400

        global shipment_counter
        shipment_counter += 1

        shipment = {
            'id': f'ship-{shipment_counter}',
            'trackingId': tracking_id,
            'carrier': carrier,
            'status': 'in_transit',
            'location': data.get('location', 'Unknown'),
            'estimatedDelivery': data.get('estimatedDelivery')
        }

        shipments.append(shipment)
        
        # Invalidate cache after new shipment
        cache.clear()
        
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
