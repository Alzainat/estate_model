from odoo import models, fields


class EstatePropertyTag(models.Model):
    _name = "estate.property.tag"
    _description = "Real Estate Property Tag"
    _order = "name"

    name = fields.Char(string="Tag Name", required=True)
    property_ids = fields.Many2many('estate.property', string='Properties')
    color = fields.Integer(string="Color")

    # --- SQL Constraints ---
    _sql_constraints = [
        ('unique_tag_name',
         'UNIQUE(name)',
         'The property tag name must be unique.'),
    ]
