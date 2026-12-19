from odoo import models, fields, api
from odoo.exceptions import ValidationError

class GatepassSlip(models.Model):
    _name = 'gatepass.slip'
    _description = 'Gatepass Slip'

    # Gatepass Number - Automatically generated using sequence
    name = fields.Char(
        string="Gatepass Number", 
        required=True, 
        copy=False, 
        readonly=True, 
        default=lambda self: self.env['ir.sequence'].next_by_code('gatepass.slip') or 'New'
    )
    # Date - Automatically set to the current date and time
    date = fields.Datetime(
        string="Date", 
        required=True, 
        default=fields.Datetime.now
    )
    # Partner - Related to a specific partner
    partner_id = fields.Many2one(
        'res.partner', 
        string="Party Name", 
        required=True
    )
    # Vehicle Number - Required for the Gatepass
    vehicle_no = fields.Char(
        string="Vehicle Number"
    )
    # Driver Name - Name of the driver
    driver_name = fields.Char(
        string="Driver Name"
    )
    # Picking Type - Inward, Outward, Internal Transfer
    picking_type = fields.Selection([
        ('inward', 'Inward'),
        ('outward', 'Outward'),
        ('internal_transfer', 'Internal Transfer')
    ], string="Picking Type", required=True, default='outward')

    # Return Type - Returnable or Non-returnable
    return_type = fields.Selection([
        ('returnable', 'Returnable'),
        ('non_returnable', 'Non Returnable')
    ], string="Return Type", required=True, default='returnable')

    # Reason for the gatepass
    reason = fields.Text(string="Reason")

    # State of the gatepass: draft, confirmed, cancelled
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled')
    ], string="Status", default='draft', required=True)

    # Stock Picking Reference, used for linking to stock.picking model
    picking_id = fields.Many2one(
        'stock.picking', 
        string="Stock Picking Reference", 
        ondelete='cascade'
    )

    # Products associated with this gatepass
    product_lines = fields.One2many(
        'gatepass.slip.line', 
        'gatepass_id', 
        string="Products"
    )

    # New fields
    responsible_id = fields.Many2one('res.users', string='Responsible', default=lambda self: self.env.user)
    created_by_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user, readonly=True)

    @api.model
    def create(self, vals):
        """ Override create to ensure gatepass number is auto-generated. """
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('gatepass.slip') or 'New'
        return super(GatepassSlip, self).create(vals)

    def action_confirm(self):
        """ Transition state to 'confirmed' after validation. """
        for rec in self:
            if not rec.product_lines:
                raise ValidationError("Please add at least one product line before confirming the gatepass.")
            rec.state = 'confirmed'

    def action_cancel(self):
        """ Transition state to 'cancelled'. """
        for rec in self:
            rec.state = 'cancelled'

    def action_set_to_draft(self):
        """ Reset state back to 'draft'. """
        for rec in self:
            rec.state = 'draft'

    def print_gatepass(self):
        """ Print the gatepass. """
        return self.env.ref('gatepass_slip.action_generate_gatepass').report_action(self)

    def print_delivery_challan(self):
        """ Print the delivery challan. """
        return self.env.ref('gatepass_slip.action_generate_delivery_challan').report_action(self)


class GatepassSlipLine(models.Model):
    _name = 'gatepass.slip.line'
    _description = 'Gatepass Slip Line'

    # Link to the Gatepass Reference
    gatepass_id = fields.Many2one(
        'gatepass.slip', 
        string="Gatepass Reference", 
        required=True, 
        ondelete='cascade'
    )
    # Link to the Product
    product_id = fields.Many2one(
        'product.product', 
        string="Product", 
        required=True
    )
    # Quantity - Ensure this is always greater than zero
    quantity = fields.Float(
        string="Quantity", 
        required=True
    )
    # Unit of Measure for the product
    uom_id = fields.Many2one(
        'uom.uom', 
        string="Unit of Measure", 
        required=True
    )

    # Source Location
    source_location = fields.Selection([
        ('partners', 'Partners'),
        ('partners_customers', 'Partners/Customers'),
        ('partners_vendors', 'Partners/Vendors'),
        ('physical_location', 'Physical Location'),
        ('virtual_location', 'Virtual Location'),
        ('zl_blr', 'ZL/BLR'),
        ('zl_sub_store', 'ZL.Sub-Store'),
        ('zl_tirchy', 'ZL/Tirchy')
    ], string="Source Location")

    # Destination Location
    destination_location = fields.Selection([
        ('partners', 'Partners'),
        ('partners_customers', 'Partners/Customers'),
        ('partners_vendors', 'Partners/Vendors'),
        ('physical_location', 'Physical Location'),
        ('virtual_location', 'Virtual Location'),
        ('zl_blr', 'ZL/BLR'),
        ('zl_sub_store', 'ZL.Sub-Store'),
        ('zl_tirchy', 'ZL/Tirchy')
    ], string="Destination Location")

    # Remarks for the product line
    remarks = fields.Text(string="Remarks")

    @api.constrains('quantity')
    def _check_quantity(self):
        """ Ensure the quantity is greater than zero. """
        for line in self:
            if line.quantity <= 0:
                raise ValidationError("Quantity must be greater than zero.")