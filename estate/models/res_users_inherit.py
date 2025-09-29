from odoo import models, fields

class ResUsers(models.Model):
    _inherit = 'res.users'

    property_ids = fields.One2many(
        'estate.property',  # related model
        'salesperson_id',   # field on estate.property
        string='Properties',
        domain=[('state', '=', 'new')]  # only list available properties
    )