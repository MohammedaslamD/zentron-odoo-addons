from odoo import fields, models

class StockPicking(models.Model):
    """ Inherit model 'stock.picking' to add additional fields for gatepass. """
    _inherit = 'stock.picking'

    # Boolean field to enable inclusion of product details in the report
    is_enable_order_line = fields.Boolean(
        string='Include Product Details',
        default=True,
        help="Enable this field if you want to include product details in the report."
    )

    # Vehicle Number field
    vehicle_no = fields.Char(
        string='Vehicle Number',
        help="Enter the vehicle number associated with this stock picking."
    )

    # Driver's Name field
    vehicle_driver_name = fields.Char(
        string='Driver Name',
        help="Enter the driver's name for the vehicle."
    )

    # Driver's Contact Number
    driver_contact_number = fields.Char(
        string='Driver Contact No',
        help="Enter the driver's contact number for communication."
    )

    # Corresponding Company field
    corresponding_company = fields.Char(
        string='Corresponding Company',
        help="Enter the corresponding company related to this stock picking."
    )
