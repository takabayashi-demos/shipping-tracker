"""Tests for shipping tracker service."""
import pytest
import json
from app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_health_check(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'UP'
    assert data['service'] == 'shipping-tracker'


def test_create_shipment(client):
    payload = {
        'trackingId': 'TRK123456',
        'carrier': 'FedEx',
        'location': 'Memphis, TN',
        'estimatedDelivery': '2026-04-20'
    }
    response = client.post('/api/v1/shipments', 
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['trackingId'] == 'TRK123456'
    assert data['carrier'] == 'FedEx'
    assert data['status'] == 'in_transit'
    assert 'id' in data


def test_create_shipment_missing_fields(client):
    payload = {'trackingId': 'TRK123'}
    response = client.post('/api/v1/shipments',
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data


def test_get_shipments(client):
    response = client.get('/api/v1/shipments')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'shipments' in data
    assert 'total' in data


def test_get_shipment_by_id(client):
    # Create a shipment first
    payload = {
        'trackingId': 'TRK789',
        'carrier': 'UPS'
    }
    create_response = client.post('/api/v1/shipments',
                                  data=json.dumps(payload),
                                  content_type='application/json')
    created = json.loads(create_response.data)
    shipment_id = created['id']
    
    # Retrieve it by ID
    response = client.get(f'/api/v1/shipments/{shipment_id}')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['id'] == shipment_id
    assert data['trackingId'] == 'TRK789'
    assert data['carrier'] == 'UPS'


def test_get_shipment_not_found(client):
    response = client.get('/api/v1/shipments/nonexistent-id')
    assert response.status_code == 404
    data = json.loads(response.data)
    assert 'error' in data
