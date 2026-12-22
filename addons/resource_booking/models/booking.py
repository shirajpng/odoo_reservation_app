from odoo import fields, models, api
from odoo.exceptions import ValidationError, AccessError
import pytz
from datetime import timedelta

class Booking(models.Model):
    _name = 'booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Booking'

    name = fields.Char(string='Name', required=True, tracking=True)
    resource_id = fields.Many2one('resource', string='Resource', required=True, ondelete='restrict', tracking=True)
    start_datetime = fields.Datetime(string='Start Date', required=True, tracking=True)
    end_datetime = fields.Datetime(string='End Date', required=True, tracking=True)
    reason = fields.Text(string='Reason For Booking', tracking=True)
    status = fields.Selection(([
        ('requested', 'Requested'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]), default='requested', required=True, string='Status', tracking=True)
    user_id = fields.Many2one('res.users', string='Booked by', default=lambda self: self.env.user, required=True, tracking=True)

    calendar_event_id = fields.Many2one(
        'calendar.event',
        string='Calendar Event',
        readonly=True,
        copy=False,
        ondelete='set null'
        )

    # for cron job to send reminder email
    reminder_sent = fields.Boolean(
        default=False, copy=False, readonly=True
    )

    @api.constrains('start_datetime', 'end_datetime')
    def _check_booking_time(self):
        for record in self:
            if record.end_datetime <= record.start_datetime:
                raise ValidationError(
                    "End time must be after start time."
                )

    @api.constrains('resource_id', 'start_datetime', 'end_datetime')
    def _check_booking_duration(self):
        for record in self:
            duration = record.end_datetime - record.start_datetime
            hours = duration.total_seconds() / 3600

            if hours > record.resource_id.max_booking_duration:
                raise ValidationError(
                    "Maximum booking duration exceeded."
                )

    @api.constrains('resource_id', 'start_datetime', 'end_datetime', 'status')
    def _check_booking_conflict(self):
        for record in self:
            if record.status not in ['requested', 'confirmed']:
                continue

            conflict = self.sudo().search([
                ('id', '!=', record.id),
                ('resource_id', '=', record.resource_id.id),
                ('status', 'in', ['requested', 'confirmed']),
                ('start_datetime', '<', record.end_datetime),
                ('end_datetime', '>', record.start_datetime),
            ], limit=1)

            if conflict:
                raise ValidationError(
                    "This resource is already booked during the selected time."
                )

    @api.constrains('resource_id', 'start_datetime', 'end_datetime', 'status')
    def _check_availability(self):
        timezone = pytz.timezone('Asia/Bangkok')

        for record in self:
            if record.status not in ['requested', 'confirmed']:
                continue

            resource = record.resource_id
            start = pytz.UTC.localize(record.start_datetime).astimezone(timezone)
            end = pytz.UTC.localize(record.end_datetime).astimezone(timezone)

            if start.date() != end.date():
                raise ValidationError(
                    "Bookings must be within the same day."
                )

            if start.weekday() >= 5 and not resource.weekends_available:
                raise ValidationError(
                    "This resource is unavailable on weekends."
                )

            start_hour = (start.hour + start.minute / 60 + start.second / 3600)
            end_hour = (end.hour + end.minute / 60 + end.second / 3600)

            if (start_hour < resource.opening_hour or end_hour > resource.closing_hour):
                raise ValidationError(
                    "Booking is outside resource opening hours."
                )

    def action_confirm(self):
        self.write({'status': 'confirmed'})

    def action_cancel(self):
        self.write({'status': 'cancelled'})

    def action_complete(self):
        self.write({'status': 'completed'})

    def _is_booking_manager(self):
        return self.env.su or self.env.user.has_group(
            'resource_booking.group_booking_manager'
        )


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('status', 'requested') != 'requested':
                raise ValidationError(
                    "New bookings must be requested."
                )

            vals['status'] = 'requested'

            if not self._is_booking_manager():
                vals['user_id'] = self.env.uid

        return super().create(vals_list)


    def write(self, vals):
        transitions = {
            'requested': ['confirmed', 'cancelled'],
            'confirmed': ['cancelled', 'completed'],
            'cancelled': [],
            'completed': [],
        }

        protected_fields = {
            'name', 'resource_id', 'user_id',
            'start_datetime', 'end_datetime', 'reason'
        }

        for record in self:

            if protected_fields.intersection(vals):
                if record.status != 'requested':
                    raise ValidationError(
                        "Only requested bookings can be edited."
                    )

            if 'user_id' in vals and not self._is_booking_manager():
                raise AccessError(
                    "You cannot change the booking owner."
                )

            if 'status' in vals:
                new_status = vals['status']

                if new_status == record.status:
                    continue

                if new_status not in transitions[record.status]:
                    raise ValidationError(
                        "Invalid booking status transition."
                    )

                if new_status in ['confirmed', 'completed']:
                    if not self._is_booking_manager():
                        raise AccessError(
                            "Only managers can perform this action."
                        )

                if new_status == 'completed':
                    if record.end_datetime > fields.Datetime.now():
                        raise ValidationError(
                            "The booking has not ended yet."
                        )

        result = super().write(vals)

        if vals.get('status') == 'confirmed':
            for record in self:
                if not record.calendar_event_id:
                    event = self.env['calendar.event'].create({
                        'name': record.name,
                        'start': record.start_datetime,
                        'stop': record.end_datetime,
                        'user_id': record.user_id.id,
                        'partner_ids': [
                            (6, 0, [record.user_id.partner_id.id])
                        ],
                        'location': record.resource_id.name,
                    })

                    record.calendar_event_id = event.id

        elif vals.get('status') == 'cancelled':
            for record in self:
                if record.calendar_event_id:
                    record.calendar_event_id.unlink()

        return result


    def unlink(self):
        for record in self:
            if record.status != 'requested':
                raise ValidationError(
                    "Only requested bookings can be deleted."
            )

        return super().unlink()


    @api.model
    def _cron_send_reminders(self):
        now = fields.Datetime.now()
        upcoming = now + timedelta(minutes=30)

        bookings = self.sudo().search([
            ('status', '=', 'confirmed'),
            ('reminder_sent', '=', False),
            ('start_datetime', '>', now),
            ('start_datetime', '<=', upcoming),
        ])

        for record in bookings:
            record.message_post(
                body="Reminder: Your booking starts within 30 minutes.",
                partner_ids=[record.user_id.partner_id.id],
                message_type='comment',
                subtype_xmlid='mail.mt_comment'
            )

            record.reminder_sent = True

    # Cron job to automatically complete bookings that have ended
    @api.model
    def _cron_complete_bookings(self):
        bookings = self.sudo().search([
            ('status', '=', 'confirmed'),
            ('end_datetime', '<=', fields.Datetime.now()),
        ])

        bookings.action_complete()

    @api.model
    def _cron_cancel_unconfirmed_bookings(self):
        cutoff = fields.Datetime.now() - timedelta(minutes=5)

        bookings = self.sudo().search([
            ('status', '=', 'requested'),
            ('start_datetime', '<=', cutoff),
        ])

        for record in bookings:
            record.action_cancel()

            record.message_post(
                body="Booking automatically cancelled because it was not confirmed within 5 minutes after its start time."
            )