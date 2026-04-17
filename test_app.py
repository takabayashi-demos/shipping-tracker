"""Security tests for shipping tracker service."""
import unittest
import json
from app import app

class SecurityTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_tracking_id_too_long(self):
        """Test that overly long tracking IDs are rejected."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'A' * 51,
                                    'carrier': 'UPS'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('maximum length', data['error'])

    def test_tracking_id_invalid_characters(self):
        """Test that tracking IDs with special characters are rejected."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'ABC123<script>alert(1)</script>',
                                    'carrier': 'FedEx'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('invalid characters', data['error'])

    def test_invalid_carrier(self):
        """Test that invalid carriers are rejected."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'ABC123',
                                    'carrier': 'InvalidCarrier'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('Invalid carrier', data['error'])

    def test_location_too_long(self):
        """Test that overly long locations are rejected."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'ABC123',
                                    'carrier': 'USPS',
                                    'location': 'A' * 201
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('maximum length', data['error'])

    def test_location_html_injection(self):
        """Test that HTML/script tags in location are blocked."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'ABC123',
                                    'carrier': 'USPS',
                                    'location': '<img src=x onerror=alert(1)>'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('invalid characters', data['error'])

    def test_invalid_date_format(self):
        """Test that invalid date formats are rejected."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'ABC123',
                                    'carrier': 'DHL',
                                    'estimatedDelivery': 'not-a-date'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('ISO 8601', data['error'])

    def test_sql_injection_attempt(self):
        """Test that SQL injection attempts in tracking ID are blocked."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': "ABC'; DROP TABLE shipments; --",
                                    'carrier': 'FedEx'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('invalid characters', data['error'])

    def test_valid_shipment_creation(self):
        """Test that valid shipments are accepted."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({
                                    'trackingId': 'ABC123456',
                                    'carrier': 'UPS',
                                    'location': 'Memphis, TN',
                                    'estimatedDelivery': '2026-04-20T14:30:00'
                                }),
                                content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['trackingId'], 'ABC123456')
        self.assertEqual(data['carrier'], 'UPS')
        self.assertEqual(data['location'], 'Memphis, TN')

    def test_missing_required_fields(self):
        """Test that missing required fields are rejected."""
        response = self.app.post('/api/v1/shipments',
                                data=json.dumps({}),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)

if __name__ == '__main__':
    unittest.main()
