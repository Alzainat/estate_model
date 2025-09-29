from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date, timedelta


class EstatePropertyOffer(models.Model):
    _name = 'estate.property.offer'
    _description = 'Property Offer'
    _order = "price desc"


    # --- Fields ---
    price = fields.Float(string="Price", required=True)
    status = fields.Selection(
        [('accepted', 'Accepted'), ('refused', 'Refused')],
        string="Status",
        copy=False
    )
    partner_id = fields.Many2one('res.partner', string="Partner", required=True)
    property_id = fields.Many2one('estate.property', string="Property", required=True)
    property_type_id = fields.Many2one(
        related="property_id.property_type_id",
        store=True,
        readonly=True,
    )

    validity = fields.Integer(string="Validity (days)", default=7)
    date_deadline = fields.Date(
        string="Deadline",
        compute="_compute_date_deadline",
        inverse="_inverse_date_deadline",
        store=True
    )

    # --- Compute & Inverse Methods ---
    @api.depends('create_date', 'validity')
    def _compute_date_deadline(self):
        for offer in self:
            start_date = offer.create_date.date() if offer.create_date else date.today()
            offer.date_deadline = start_date + timedelta(days=offer.validity)

    def _inverse_date_deadline(self):
        for offer in self:
            start_date = offer.create_date.date() if offer.create_date else date.today()
            offer.validity = (offer.date_deadline - start_date).days

    # --- Action Buttons ---
    def action_accept(self):
        for offer in self:
            if offer.status == 'accepted':
                continue  # already accepted

            # Ensure no other offer is accepted for this property
            accepted_offer = self.env['estate.property.offer'].search([
                ('property_id', '=', offer.property_id.id),
                ('status', '=', 'accepted')
            ])
            if accepted_offer:
                raise UserError("Another offer has already been accepted for this property.")

            offer.status = 'accepted'
            offer.property_id.state = 'offer_accepted'
            offer.property_id.buyer_id = offer.partner_id
            offer.property_id.selling_price = offer.price

    def action_refuse(self):
        for offer in self:
            offer.status = 'refused'

    @api.model
    def create(self, vals):
        # Find property linked to this offer
        property_id = vals.get("property_id")
        property_record = self.env["estate.property"].browse(property_id)

        # ✅ 1. Check amount against existing offers
        if vals.get("price") and property_record.offer_ids:
            max_offer = max(property_record.offer_ids.mapped("price"))
            if vals["price"] < max_offer:
                raise UserError(
                    _("You cannot create an offer lower than an existing offer (%.2f).") % max_offer
                )

        # ✅ 2. Update property state
        if property_record.state == "new":
            property_record.state = "offer_received"

        return super().create(vals)

    # --- SQL Constraints ---
    _sql_constraints = [
        ('check_offer_price_positive',
         'CHECK(price > 0)',
         'The offer price must be strictly positive.'),
    ]


