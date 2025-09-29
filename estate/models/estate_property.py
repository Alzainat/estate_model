from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero
from datetime import date, timedelta


class EstateProperty(models.Model):
    _name = "estate.property"
    _description = "Real Estate Property"
    _order = "id desc"


    # --- Fields ---
    name = fields.Char(string="Name", required=True)
    description = fields.Text(string="Description")
    postcode = fields.Char(string="Postcode")
    date_availability = fields.Date(
        string="Availability Date",
        copy=False,
        default=lambda self: date.today() + timedelta(days=90)
    )
    expected_price = fields.Float(string="Expected Price", required=True, default=0.0)
    selling_price = fields.Float(string="Selling Price", readonly=True, copy=False)
    bedrooms = fields.Integer(string="Bedrooms", default=2)
    living_area = fields.Float(string='Living Area')
    facades = fields.Integer(string="Facades")
    garage = fields.Boolean(string="Garage")
    garden = fields.Boolean(string="Garden")
    garden_area = fields.Float(string='Garden Area')
    total_area = fields.Float(
        string='Total Area',
        compute='_compute_total_area',
        store=True
    )
    garden_orientation = fields.Selection(
        [
            ("north", "North"),
            ("south", "South"),
            ("east", "East"),
            ("west", "West"),
        ],
        string="Garden Orientation",
    )
    active = fields.Boolean(string="Active", default=True)
    state = fields.Selection(
        string="Status",
        selection=[
            ('new', 'New'),
            ('offer_received', 'Offer Received'),
            ('offer_accepted', 'Offer Accepted'),
            ('sold', 'Sold'),
            ('cancelled', 'Cancelled'),
        ],
        required=True,
        copy=False,
        default='new'
    )
    property_type_id = fields.Many2one(
        "estate.property.type",
        string="Property Type"
    )
    buyer_id = fields.Many2one(
        'res.partner',
        string='Buyer',
        copy=False
    )
    salesperson_id = fields.Many2one(
        'res.users',
        string='Salesperson',
        default=lambda self: self.env.user
    )
    tag_ids = fields.Many2many(
        comodel_name='estate.property.tag',
        relation='estate_property_tag_rel',
        column1='property_id',
        column2='tag_id',
        string='Tags'
    )
    offer_ids = fields.One2many('estate.property.offer', 'property_id', string="Offers")

    best_price = fields.Float(
        string='Best Price',
        compute='_compute_best_price',
        store=True
    )

    # --- Compute Methods ---
    @api.depends('living_area', 'garden_area')
    def _compute_total_area(self):
        for record in self:
            record.total_area = (record.living_area or 0) + (record.garden_area or 0)

    @api.depends('offer_ids.price')
    def _compute_best_price(self):
        for property in self:
            property.best_price = max(property.offer_ids.mapped('price'), default=0.0)

    # --- Onchange Methods ---
    @api.onchange('garden')
    def _onchange_garden(self):
        if self.garden:
            self.garden_area = 10
            self.garden_orientation = 'north'
        else:
            self.garden_area = 0
            self.garden_orientation = False

    # --- Action Buttons ---
    def action_cancel(self):
        for prop in self:
            if prop.state == 'sold':
                raise UserError("A sold property cannot be cancelled.")
            prop.state = 'cancelled'

    def action_sold(self):
        for prop in self:
            if prop.state == 'cancelled':
                raise UserError("A cancelled property cannot be set as sold.")
            prop.state = 'sold'

    # --- SQL Constraints ---
    _sql_constraints = [
        ('check_expected_price_positive',
         'CHECK(expected_price > 0)',
         'The expected price must be strictly positive.'),
        ('check_selling_price_positive',
         'CHECK(selling_price >= 0)',
         'The selling price must be positive.'),
    ]

    # --- Python Constraints ---
    @api.constrains('selling_price', 'expected_price')
    def _check_selling_price(self):
        for record in self:
            # Skip check if selling_price = 0.0 (no offer accepted yet)
            if float_is_zero(record.selling_price, precision_digits=2):
                continue

            min_price = record.expected_price * 0.9
            if float_compare(record.selling_price, min_price, precision_digits=2) < 0:
                raise ValidationError(
                    "The selling price cannot be lower than 90% of the expected price!"
                )

    def unlink(self):
        for record in self:
            if record.state not in ("new", "cancelled"):
                raise UserError(
                    _("You cannot delete a property unless it is New or Cancelled.")
                )
        return super().unlink()

