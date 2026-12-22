
{
    "name": "Book Resources",
    "version": "19.0.1.0.0",
    "author": "Shiraj P",
    "summary": "Book rooms and equipments",
    "category": "Booking",
    "depends": ["base", "mail", "calendar"],
    "data": [
        "security/booking_security.xml",
        "security/ir.model.access.csv",
        "data/resource_data.xml",
        "views/resource_views.xml",
        "views/booking_views.xml",
        "views/menus.xml",
        'data/booking_cron.xml',
    ],
    "installable": True,
    "application": True,
    "license": "LGPL-3",
}
