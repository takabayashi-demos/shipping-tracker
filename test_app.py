"""Tests for shipping tracker microservice."""
import pytest
import json
from app import app, validate_tracking_id, validate_carrier, sanitize_string

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health(client):
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json['status'] == 'UP'

def test_create_shipment_valid(client):
    response = client.post('/api/v1/shipments',
                          data=json.dumps({
                              'trackingId': '1Z999AA10123456784',
                              'carrier': 'UPS',
                              'location': 'Dallas, TX'
                          }),
                          content_type='application/json')
    assert response.status_code == 201
    assert response.json['trackingId'] == '1Z999AA10123456784'
    assert response.json['carrier'] == 'ups'

def test_create_shipment_missing_fields(client):
    response = client.post('/api/v1/shipments',
                          data=json.dumps({'trackingId': '123'}),
                          content_type='application/json')
    assert response.status_code == 400
    assert 'error' in response.json

def test_create_shipment_invalid_tracking_id(client):
    # Test with special characters
    response = client.post('/api/v1/shipments',
                          data=json.dumps({
                              'trackingId': '123; DROP TABLE shipments;',
                              'carrier': 'fedex'
                          }),
                          content_type='application/json')
    assert response.status_code == 400
    assert 'invalid characters' in response.json['error'].lower()

def test_create_shipment_tracking_id_too_long(client):
    response = client.post('/api/v1/shipments',
                          data=json.dumps({
                              'trackingId': 'A' * 100,
                              'carrier': 'fedex'
                          }),
                          content_type='application/json')
    assert response.status_code == 400
    assert 'maximum length' in response.json['error'].lower()

def test_create_shipment_invalid_carrier(client):
    response = client.post('/api/v1/shipments',
                          data=json.dumps({
                              'trackingId': '123456',
                              'carrier': 'unknown-carrier'
                          }),
                          content_type='application/json')
    assert response.status_code == 400
    assert 'must be one of' in response.json['error'].lower()

def test_validate_tracking_id():
    # Valid cases
    valid, error = validate_tracking_id('1Z999AA10123456784')
    assert valid is True
    
    valid, error = validate_tracking_id('TRACK-123_ABC')
    assert valid is True
    
    # Invalid cases
    valid, error = validate_tracking_id('')
    assert valid is False
    
    valid, error = validate_tracking_id('123; DROP TABLE')
    assert valid is False
    
    valid, error = validate_tracking_id('A' * 100)
    assert valid is False

def test_validate_carrier():
    # Valid cases
    valid, error = validate_carrier('fedex')
    assert valid is True
    
    valid, error = validate_carrier('UPS')
    assert valid is True
    
    # Invalid cases
    valid, error = validate_carrier('')
    assert valid is False
    
    valid, error = validate_carrier('random-carrier')
    assert valid is False

def test_sanitize_string():
    assert sanitize_string('  test  ', 10) == 'test'
    assert sanitize_string('a' * 100, 10) == 'a' * 10
    assert sanitize_string(123, 10) == '123'

def test_get_shipments(client):
    # Create a shipment first
    client.post('/api/v1/shipments',
               data=json.dumps({
                   'trackingId': 'TEST123',
                   'carrier': 'fedex'
               }),
               content_type='application/json')
    
    response = client.get('/api/v1/shipments')
    assert response.status_code == 200
    assert 'shipments' in response.json
    assert 'total' in response.json
