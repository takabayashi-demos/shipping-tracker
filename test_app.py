"""Tests for shipping tracker service."""
import pytest
import json
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health_endpoint(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'UP'
    assert data['service'] == 'shipping-tracker'

def test_get_shipments_default_limit(client):
    response = client.get('/api/v1/shipments')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'shipments' in data
    assert 'total' in data

def test_get_shipments_with_valid_limit(client):
    response = client.get('/api/v1/shipments?limit=10')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'shipments' in data

def test_get_shipments_with_invalid_limit(client):
    response = client.get('/api/v1/shipments?limit=invalid')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert 'Invalid limit parameter' in data['error']

def test_get_shipments_with_float_limit(client):
    response = client.get('/api/v1/shipments?limit=12.5')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data

def test_create_shipment_success(client):
    shipment_data = {
        'trackingId': 'TRACK123',
        'carrier': 'FedEx',
        'location': 'Dallas, TX',
        'estimatedDelivery': '2026-04-20'
    }
    response = client.post('/api/v1/shipments',
                          data=json.dumps(shipment_data),
                          content_type='application/json')
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['trackingId'] == 'TRACK123'
    assert data['carrier'] == 'FedEx'
    assert 'id' in data

def test_create_shipment_missing_fields(client):
    shipment_data = {'trackingId': 'TRACK456'}
    response = client.post('/api/v1/shipments',
                          data=json.dumps(shipment_data),
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert 'Missing required fields' in data['error']
