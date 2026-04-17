"""Shipping tracker microservice."""
import os
import logging
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

shipments = []
shipment_counter = 0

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

@app.route('/api/v1/shipments/<shipment_id>', methods=['GET'])
def get_shipment(shipment_id):
    shipment = next((s for s in shipments if s['id'] == shipment_id), None)
    if not shipment:
        return jsonify({'error': 'Shipment not found'}), 404
    return jsonify(shipment)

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
