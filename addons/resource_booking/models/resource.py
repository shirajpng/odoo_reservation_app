from odoo import fields, models, api
from odoo.exceptions import ValidationError

class Resource(models.Model):
    _name = 'resource'
    _description = 'Resource'

    name = fields.Char(string='Resource Name', required=True)
    type = fields.Selection(([
        ('room', 'Room'),
        ('equipment', 'Equipment')
    ]), string='Resource Type', required=True)
    description = fields.Text(string='Description')
    # quantity = fields.Integer(string='Quantity', required=True, default=1)
    max_booking_duration = fields.Integer(string='Max Booking Duration (hours)', required=True, default=1)
    status = fields.Boolean(string='Status', default=True)
    booking_ids = fields.One2many('booking', 'resource_id', string='Bookings')

    opening_hour = fields.Float(string='Opening Time', default=8.0, required=True)
    closing_hour = fields.Float(string='Closing Time', default=17.0, required=True)
    weekends_available = fields.Boolean(string='Available on Weekends', default=False)

    @api.constrains('max_booking_duration')
    def _check_max_duration(self):
        for record in self:
            if record.max_booking_duration <= 0:
                raise ValidationError(
                    "Maximum booking duration must be positive."
                )

    @api.constrains('opening_hour', 'closing_hour')
    def _check_opening_hours(self):
        for record in self:
            if not (0 <= record.opening_hour < record.closing_hour <= 24):  # used 24 hour format for validation
                raise ValidationError(
                    "Invalid opening or closing hours."
                )