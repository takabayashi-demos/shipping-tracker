"""Tests for shipping tracker service."""
import pytest
import json
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_get_shipments_with_negative_limit(client):
    """Test that negative limit returns 400 error."""
    response = client.get('/api/v1/shipments?limit=-10')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert 'positive integer' in data['error']

def test_get_shipments_with_invalid_limit(client):
    """Test that non-integer limit returns 400 error."""
    response = client.get('/api/v1/shipments?limit=abc')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert 'Invalid limit' in data['error']

def test_get_shipments_with_valid_limit(client):
    """Test that valid limit works correctly."""
    response = client.get('/api/v1/shipments?limit=10')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'shipments' in data
    assert 'total' in data

def test_get_shipments_with_zero_limit(client):
    """Test that zero limit returns 400 error."""
    response = client.get('/api/v1/shipments?limit=0')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data

def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'UP'
    assert data['service'] == 'shipping-tracker'
