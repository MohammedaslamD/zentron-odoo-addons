# -*- coding: utf-8 -*-
from datetime import datetime
from odoo import api, fields, models,_
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)


class QualityMeasure(models.Model):
    _name = 'quality.measure'   
    _inherit = ['mail.thread']
    _description = 'Quality Measure'
    _order = "id desc"

    name = fields.Char('Name', required=True)
    product_id = fields.Many2one('product.product', string='Product',
                                 index=True, ondelete='cascade',
                                 tracking=True)
    product_template_id = fields.Many2one('product.template',
                                          string='Product Template',
                                          related='product_id.product_tmpl_id',
                                          readonly=True)
    type = fields.Selection(
        [('quantity', 'Quantitative'),
         ('quality', 'Qualitative')],
        string='Test Type', default='quantity', required=True,
        tracking=True)
    quantity_min = fields.Float('Min-Value', tracking=True)
    quantity_max = fields.Float('Max-Value', tracking=True)
    trigger_time = fields.Many2many('stock.picking.type', string='Trigger On')
    active = fields.Boolean('Active', default=True, tracking=True)
    company_id = fields.Many2one('res.company', 'Company',
                                 default=lambda self: self.env.company, index=True)

    @api.onchange('type')
    def onchange_type(self):
        if self.type == 'quality':
            self.quantity_min = 0.0
            self.quantity_max = 0.0


class QualityAlert(models.Model):
    _name = 'quality.alert'
    _inherit = ['mail.thread']
    _description = 'Quality Alert'
    _order = "date asc, id desc"

    name = fields.Char('Name', required=True)
    date = fields.Datetime(string='Date', default=fields.Datetime.now, tracking=True)
    product_id = fields.Many2one('product.product', string='Product',
                                 index=True, ondelete='cascade')
    picking_id = fields.Many2one('stock.picking', string='Source Operation')
    origin = fields.Char(string='Source Document',
                         help="Reference of the document that produced this alert.",
                         readonly=True)
    company_id = fields.Many2one('res.company', 'Company',
                                 default=lambda self: self.env.company, index=True)
    user_id = fields.Many2one('res.users', string='Created by',
                              default=lambda self: self.env.user)
    tests = fields.One2many('quality.test', 'alert_id', string="Tests")
    final_status = fields.Selection(compute="_compute_status",
                                    selection=[('wait', 'Waiting'),
                                               ('pass', 'Passed'),
                                               ('fail', 'Failed')],
                                    store=True, string='Status',
                                    default='fail', tracking=True)
    
    description = fields.Text(string='Description')
      
    #Adding extra new fields here 
    title = fields.Text(string='Title',required=True)
    lot = fields.Text(string='Lot')
    work_center = fields.Selection([('mechanical_assembly','Mechanical Assembly'),
                                    ('electrical_integration','Electrical integration'),
                                    ('optics_integration','Optics integration'),
                                    ('calibration','Calibration'),
                                    ('software_configuration','Software configuration'),
                                    ('Segment Assembly','Segment Assembly'),
                                    ('electrical_&_terminal_wiring','Electrical & Terminal wiring'),
                                    ('labour_cost','Labour Cost')
                                    ],required=True)
    
    root_cause = fields.Selection([('workcenter_failure','Workcenter Failure'),
                                   ('parts_quality','Parts Quality'),
                                   ('work_operation','Work Operation'),
                                   ('others','Others')
                                  ])
    priority = fields.Selection([
        ('1', '★'),
        ('2', '★★'),
        ('3', '★★★'),
    ], string='Priority', default='1', required=True)    
    
    team = fields.Selection([('main_quality_team','Main Quality Team')])
    
    responsible_id = fields.Many2one('res.users', string='Responsible', default=lambda self: self.env.user)

    def generate_tests(self):
        quality_measure = self.env['quality.measure']
        measures = quality_measure.search(
            [('product_id', '=', self.product_id.id),
             ('trigger_time', 'in', self.picking_id.picking_type_id.id)])
        for measure in measures:
            self.env['quality.test'].create({
                'quality_measure': measure.id,
                'alert_id': self.id,
            })

    @api.depends('tests.test_status')
    def _compute_status(self):
        for alert in self:
            failed_tests = alert.tests.filtered(lambda test: test.test_status == 'fail')
            if not alert.tests:
                alert.final_status = 'wait'
            elif failed_tests:
                alert.final_status = 'fail'
            else:
                alert.final_status = 'pass'


class QualityTest(models.Model):
    _name = 'quality.test'
    _inherit = ['mail.thread']
    _description = 'Quality Test'
    _order = "id desc"

    quality_measure = fields.Many2one('quality.measure', string='Measure',
                                      index=True, ondelete='cascade',
                                      tracking=True)
    alert_id = fields.Many2one('quality.alert', string="Quality Alert",
                               tracking=True)
    name = fields.Char('Name', related="quality_measure.name", required=True)
    product_id = fields.Many2one('product.product', string='Product',
                                 related='alert_id.product_id', readonly=True)
    test_type = fields.Selection(related='quality_measure.type',
                                 string='Test Type', required=True,
                                 readonly=True)
    quantity_min = fields.Float(related='quality_measure.quantity_min',
                                string='Min-Value', store=True, readonly=True)
    quantity_max = fields.Float(related='quality_measure.quantity_max',
                                string='Max-Value ', store=True, readonly=True)
    test_user_id = fields.Many2one('res.users', string='Assigned to',
                                   tracking=True)
    test_result = fields.Float(string='Result', tracking=True)
    test_result2 = fields.Selection([
        ('satisfied', 'Satisfied'),
        ('unsatisfied', 'Unsatisfied')], string='Result',
        tracking=True)
    test_status = fields.Selection(compute="_compute_status",
                                   selection=[('pass', 'Passed'),
                                              ('fail', 'Failed')],
                                   store=True, string='Status',
                                   tracking=True)

    @api.depends('test_result', 'test_result2')
    def _compute_status(self):
        for test in self:
            if test.test_type == 'quantity':
                if test.quantity_min <= test.test_result <= test.quantity_max:
                    test.test_status = 'pass'
                else:
                    test.test_status = 'fail'
            else:
                if test.test_result2 == 'satisfied':
                    test.test_status = 'pass'
                else:
                    test.test_status = 'fail'

class QualityDimension(models.Model):
    _name = 'quality.dimension'
    _description = 'Quality Dimension'

    quality_check_id = fields.Many2one('quality.check', string='Quality Check', required=True)
    drawing_dimension = fields.Text(string="Drawing Dimension")
    tolerance_plus = fields.Text(string="Tolerance (+)")
    tolerance_minus = fields.Text(string="Tolerance (-)")
    part_dimension_1 = fields.Text(string="Part Dimension 1")
    part_dimension_2 = fields.Text(string="Part Dimension 2")
    part_dimension_3 = fields.Text(string="Part Dimension 3")
    part_dimension_4 = fields.Text(string="Part Dimension 4")
    part_dimension_5 = fields.Text(string="Part Dimension 5")

class QualityCheck(models.Model):
    _name = 'quality.check'
    _inherit = ['mail.thread']
    _description = 'Quality Check'
    _order = "id desc"

    name = fields.Char('Quality Check Number', required=True, default=lambda self: self.env['ir.sequence'].next_by_code('quality.check'))
    product_id = fields.Many2one('product.product', string='Product', required=True)
    picking_id = fields.Many2one('stock.picking', string='Stock Picking', required=True)  # Link to the current stock picking
    check_date = fields.Datetime(string='Check Date', default=fields.Datetime.now)
    accepted_quantity = fields.Float(string='Accepted Quantity', required=True)
    rejected_quantity = fields.Float(string='Rejected Quantity', required=True)
    acceptance = fields.Selection([('pending', 'Pending'),('passed', 'Passed'), ('failed', 'Failed')], string='Acceptance', required=True)
    inspected_by = fields.Many2one('res.users', string='Inspected By', default=lambda self: self.env.user)
    inspected_date = fields.Datetime(string='Inspected Date', default=fields.Datetime.now)
    accepted_by = fields.Many2one('res.users', string='Accepted By')
    accepted_date = fields.Datetime(string='Accepted Date')
    rejected_by = fields.Many2one('res.users', string='Rejected By')
    rejected_date = fields.Datetime(string='Rejected Date')
    remarks = fields.Text(string='Remarks')
    instructions = fields.Text(string='Instructions')
    notes = fields.Text(string='Notes')
    
    dimensions_ids = fields.One2many('quality.dimension', 'quality_check_id', string='Dimensions')
    
    control_per = fields.Selection([
        ('operation', 'Operation'),
        ('product', 'Product'),
        ('quantity', 'Quantity')
    ], string='Control Per')

    product_line = fields.Selection([
        ('imm', 'IMM'),
        ('hortisort', 'HORTISORT'),
        ('gtron', 'GTRON'),
        ('i_turn', 'I-TURN'),
        ('gtron_reeler', 'GTRON-REELER'),
        ('general', 'GENERAL'),
        ('cotton_picker', 'COTTON PICKER')
    ], string='Product Line')

    type = fields.Selection([
        ('instructions', 'Instructions'),
        ('pass_fail', 'Pass - Fail'),
        ('measure', 'Measure'),
        ('register_consumed_materials', 'Register Consumed Materials'),
        ('register_by_products', 'Register By-products'),
        ('print_label', 'Print label')
    ], string='Type')

    team = fields.Selection([
        ('main_quality_team', 'Main Quality Team')
    ], string='Team', default='main_quality_team')
    
    status = fields.Selection([
        ('to_do', 'To Do'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
    ], string='Status', required=True, default='to_do')

    @api.model
    def create(self, vals):
        # Ensure vals is a dictionary
        if not isinstance(vals, dict):
            raise ValueError("Expected a dictionary for vals.")
        
        # Set default values or modify vals as needed
        if 'acceptance' not in vals:
            vals['acceptance'] = 'passed'  # Set default acceptance value
        
        return super(QualityCheck, self).create(vals)

    def action_view_quality_alerts(self):
        """Open the quality alerts associated with this quality check."""
        action = self.env.ref('your_module_name.action_quality_alert').read()[0]
        action['domain'] = [('quality_check_id', '=', self.id)]
        return action
     
    #quality pass
    def action_pass(self):
        """Mark the quality check as passed."""
        # Check if both accepted and rejected quantities are zero
        if self.accepted_quantity <= 0:
            raise UserError("You must enter a positive accepted quantity or a rejected quantity to pass the quality check.")
        
        # If accepted quantity is greater than zero, allow passing
        if self.accepted_quantity > 0:
            self.write({
                'acceptance': 'passed',
                'status': 'passed',  # Update status to passed
                'rejected_quantity': 0.0,  # Reset rejected quantity if passed
            })
            self.message_post(body=_("Quality check passed for %s." % self.product_id.name))
            _logger.info("Quality check passed for product: %s", self.product_id.name)
        else:
            # If accepted quantity is zero but rejected quantity is not, you can handle it as needed
            raise UserError("Accepted quantity must be greater than zero to pass the quality check.")
           
    #quality fail
    def action_fail(self):
        """Mark the quality check as failed."""
        self.write({
            'acceptance': 'failed',
            'status': 'failed',  # Update status to failed
        })
        self.message_post(body=_("Quality check failed for %s." % self.product_id.name))
           
    #quality alert 
    def action_create_alert(self):
        """Create an alert for the quality check."""
        # Implement your alert creation logic here
        alert_message = "Alert created for product: %s with quality check reference: %s" % (self.product_id.name, self.name)
        self.message_post(body=alert_message)
        # You can also create a new alert record in another model if needed
    
    def action_create_action(self):
        alert_action = "Alert action created"
        self.message_post(body=alert_action)
        
    @api.constrains('accepted_quantity', 'rejected_quantity')
    def _check_quantities(self):
        """Ensure accepted and rejected quantities are non-negative."""
        for record in self:
            if record.accepted_quantity < 0 or record.rejected_quantity < 0:
                raise UserError(_('Accepted and rejected quantities must be non-negative.'))

    def get_quality_check_summary(self):
        """Get a summary of the quality check."""
        summary = {}
        for record in self:
            summary[record.id] = {
                'name': record.name,
                'acceptance': record.acceptance,
                'checked_by': record.inspected_by.name,
                'check_date': record.check_date,
                'remarks': record.remarks,
            }
        return summary
    
    @api.model
    def get_checks_for_product(self, product_id):
        """Get all quality checks for a specific product."""
        return self.search([('product_id', '=', product_id)])

    def action_view_quality_checks(self):
        """Open the quality checks associated with this product."""
        action = self.env.ref('your_module_name.action_quality_check').read()[0]
        action['domain'] = [('product_id', '=', self.product_id.id)]
        return action
    
    @api.model
    def create_quality_check_from_product(self, product_id, picking_id):
        """Create a quality check from a product and picking."""
        return self.create({
            'product_id': product_id,
            'picking_id': picking_id,
            'accepted_quantity': 0.0,  # Default value
            'rejected_quantity': 0.0,  # Default value
            'acceptance': 'passed',  # Default value
        })
        
class QualityCheckWizard(models.TransientModel):
    _name = 'quality.check.wizard'
    _description = 'Quality Check Wizard'

    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order', required=True)
    product_ids = fields.Many2many('product.product', string='Products', required=True)

    def create_quality_checks(self):
        """Create quality check records for each selected product."""
        if not self.product_ids:
            raise UserError("No products selected for quality check.")

        quality_check_model = self.env['quality.check']
        for product in self.product_ids:
            # Create a quality check record for each product
            quality_check_model.create({
                'product_id': product.id,
                'picking_id': self.purchase_order_id.picking_ids[0].id,  # Assuming the first picking
                'accepted_quantity': 0,  # Default value, can be modified as needed
                'rejected_quantity': 0,  # Default value, can be modified as needed
                'acceptance': 'passed',  # Default value, can be modified as needed
                'check_date': fields.Datetime.now(),
                'inspected_by': self.env.user.id,
            })
        return True
     
    @api.model
    def default_get(self, fields):
        """Override default_get to pre-fill the wizard with products from the purchase order."""
        res = super(QualityCheckWizard, self).default_get(fields)
        if self.env.context.get('active_id'):
            purchase_order = self.env['purchase.order'].browse(self.env.context['active_id'])
            res['purchase_order_id'] = purchase_order.id
            res['product_ids'] = [(6, 0, purchase_order.order_line.mapped('product_id').ids)]
        return res
    
    