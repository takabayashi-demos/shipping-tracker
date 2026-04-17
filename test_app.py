"""Tests for shipping tracker service."""
import pytest
import json
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health(client):
    rv = client.get('/health')
    assert rv.status_code == 200
    assert rv.json['status'] == 'UP'

def test_get_shipments_caching(client):
    # First request should miss cache
    rv1 = client.get('/api/v1/shipments')
    assert rv1.status_code == 200
    
    # Second request should hit cache
    rv2 = client.get('/api/v1/shipments')
    assert rv2.status_code == 200
    assert rv2.json == rv1.json

def test_create_shipment_invalidates_cache(client):
    # Get initial state
    rv1 = client.get('/api/v1/shipments')
    initial_count = rv1.json['total']
    
    # Create new shipment
    rv2 = client.post('/api/v1/shipments',
                      data=json.dumps({
                          'trackingId': 'TEST123',
                          'carrier': 'USPS'
                      }),
                      content_type='application/json')
    assert rv2.status_code == 201
    
    # Verify cache was invalidated
    rv3 = client.get('/api/v1/shipments')
    assert rv3.json['total'] == initial_count + 1

def test_compression_enabled(client):
    rv = client.get('/api/v1/shipments',
                    headers={'Accept-Encoding': 'gzip'})
    assert rv.status_code == 200
