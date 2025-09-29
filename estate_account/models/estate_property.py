from odoo import models, fields, api

class EstateProperty(models.Model):
    _inherit = "estate.property"

    def action_sold(self):
        # Call original action first
        res = super().action_sold()

        for property in self:
            if property.buyer_id:  # make sure there's a buyer
                # Prepare invoice values with two lines
                move_vals = {
                    "partner_id": property.buyer_id.id,  # Customer
                    "move_type": "out_invoice",          # Customer Invoice
                    "invoice_date": fields.Date.today(), # Optional, sets invoice date
                    "invoice_line_ids": [
                        (0, 0, {
                            "name": "6% of selling price",
                            "quantity": 1,
                            "price_unit": property.selling_price * 0.06,
                        }),
                        (0, 0, {
                            "name": "Administrative fees",
                            "quantity": 1,
                            "price_unit": 100.00,
                        }),
                    ],
                }

                # Create the invoice
                invoice = self.env["account.move"].create(move_vals)

                # For debugging / confirmation
                print(f"✅ Draft invoice created for property {property.name}: {invoice.name}")

        return res