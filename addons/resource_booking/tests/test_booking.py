from datetime import datetime
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestBooking(TransactionCase):

    def setUp(self):
        super().setUp()

        self.resource = self.env['resource'].create({
            'name': 'Test Room',
            'type': 'room',
            'max_booking_duration': 3,
            'status': True,
            'opening_hour': 8,
            'closing_hour': 17,
        })

        self.booking = self.env['booking']

    def test_valid_booking(self):
        record = self.booking.create({
            'name': 'Test Booking',
            'resource_id': self.resource.id,
            'start_datetime': datetime(2027, 1, 4, 3, 0),
            'end_datetime': datetime(2027, 1, 4, 4, 0),
        })

        self.assertEqual(record.status, 'requested')

    def test_invalid_time(self):
        with self.assertRaises(ValidationError):
            with self.env.cr.savepoint():
                self.booking.create({
                    'name': 'Invalid Booking',
                    'resource_id': self.resource.id,
                    'start_datetime': datetime(2027, 1, 4, 4, 0),
                    'end_datetime': datetime(2027, 1, 4, 3, 0),
                })

    def test_overlapping_booking(self):
        values = {
            'name': 'First Booking',
            'resource_id': self.resource.id,
            'start_datetime': datetime(2027, 1, 4, 3, 0),
            'end_datetime': datetime(2027, 1, 4, 4, 0),
        }

        self.booking.create(values)

        with self.assertRaises(ValidationError):
            with self.env.cr.savepoint():
                self.booking.create({
                    **values,
                    'name': 'Overlapping Booking',
                })