"""Tests for shipping tracker microservice."""
import pytest
import json
from app import app, MAX_SHIPMENTS, shipments, shipments_lock

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture(autouse=True)
def reset_shipments():
    """Reset global state before each test."""
    with shipments_lock:
        shipments.clear()
    yield

def test_health_endpoint(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'UP'
    assert data['service'] == 'shipping-tracker'

def test_create_shipment(client):
    payload = {
        'trackingId': 'TRACK123',
        'carrier': 'FedEx',
        'location': 'Memphis, TN'
    }
    response = client.post('/api/v1/shipments', 
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['trackingId'] == 'TRACK123'
    assert data['carrier'] == 'FedEx'
    assert data['status'] == 'in_transit'

def test_shipments_max_limit_enforced(client):
    """Test that shipments list doesn't exceed MAX_SHIPMENTS."""
    # Create more shipments than the limit
    for i in range(MAX_SHIPMENTS + 100):
        payload = {
            'trackingId': f'TRACK{i}',
            'carrier': 'UPS'
        }
        client.post('/api/v1/shipments',
                   data=json.dumps(payload),
                   content_type='application/json')
    
    # Verify list size is capped
    with shipments_lock:
        assert len(shipments) == MAX_SHIPMENTS

def test_shipments_fifo_eviction(client):
    """Test that oldest shipments are evicted first."""
    # Create shipments up to the limit
    for i in range(MAX_SHIPMENTS + 5):
        payload = {
            'trackingId': f'TRACK{i:05d}',
            'carrier': 'USPS'
        }
        client.post('/api/v1/shipments',
                   data=json.dumps(payload),
                   content_type='application/json')
    
    # Verify oldest shipments (0-4) are evicted
    response = client.get('/api/v1/shipments?limit=200')
    data = json.loads(response.data)
    tracking_ids = [s['trackingId'] for s in data['shipments']]
    
    assert 'TRACK00000' not in tracking_ids
    assert 'TRACK00004' not in tracking_ids
    assert f'TRACK{MAX_SHIPMENTS + 4:05d}' in tracking_ids

def test_missing_required_fields(client):
    payload = {'trackingId': 'TRACK999'}
    response = client.post('/api/v1/shipments',
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
