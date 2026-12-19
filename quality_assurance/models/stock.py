# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)

class StockPicking(models.Model):
    _inherit = "stock.picking"

    alert_count = fields.Integer(compute='_compute_alert', string='Quality Alerts', store=True, default=0)
    alert_ids = fields.Many2many('quality.alert', compute='_compute_alert', string='Quality Alerts', copy=False, store=True)

    check_count = fields.Integer(compute='_compute_check', string='Quality Checks', store=True, default=0)
    check_ids = fields.Many2many('quality.check', compute='_compute_check', string='Quality Checks', copy=False, store=True)

    @api.depends('move_ids')
    def _compute_alert(self):
        for picking in self:
            alerts = self.env['quality.alert'].search([('picking_id', '=', picking.id)])
            picking.alert_ids = alerts
            picking.alert_count = len(alerts)

    @api.depends('move_ids')
    def _compute_check(self):
        for picking in self:
            checks = self.env['quality.check'].search([('picking_id', '=', picking.id)])
            picking.check_ids = checks
            # Count how many checks are pending
            pending_checks = checks.filtered(lambda c: c.status != 'passed')
            picking.check_count = len(pending_checks)

    def quality_alert_action(self):
        action = self.env.ref('quality_assurance.quality_alert_action').sudo()
        result = action.read()[0]
        result.pop('id', None)
        result['context'] = {}
        alert_ids = self.mapped('alert_ids').ids

        if len(alert_ids) > 1:
            result['domain'] = [('id', 'in', alert_ids)]
        elif len(alert_ids) == 1:
            form_view = self.env.ref('quality_assurance.quality_alert_form', raise_if_not_found=False)
            result['views'] = [(form_view.id, 'form')] if form_view else []
            result['res_id'] = alert_ids[0]
        return result

    # def quality_check_action(self):
    #     action = self.env.ref('quality_assurance.quality_check_action').sudo()
    #     result = action.read()[0]
    #     result.pop('id', None)
    #     result['context'] = {}
    #     check_ids = self.mapped('check_ids').ids

    #     if len(check_ids) > 1:
    #         result['domain'] = [('id', 'in', check_ids)]
    #     elif len(check_ids) == 1:
    #         form_view = self.env.ref('quality_assurance.quality_check_form', raise_if_not_found=False)
    #         result['views'] = [(form_view.id, 'form')] if form_view else []
    #         result['res_id'] = check_ids[0]
    #     return result
    
    #this is the main important code which is avoiding the repeating quality checks and also perfectly sstoring the data even i come ack
    def quality_check_action(self):
        QualityCheck = self.env['quality.check']
        quality_checks = []

        # Ensure there is at least one purchase order associated with this picking
        if not self.purchase_id:
            raise UserError("No purchase order found for this picking.")

        # Access the order lines from the associated purchase order
        for line in self.purchase_id.order_line:
            # Check if a quality check already exists for this product and the current picking
            quality_check = QualityCheck.search([
                ('product_id', '=', line.product_id.id),
                ('picking_id', '=', self.id)  # Ensure we check against the current picking
            ], limit=1)

            if not quality_check:
                # Create a new quality check record if it doesn't exist
                quality_check = QualityCheck.create({
                    'product_id': line.product_id.id,
                    'picking_id': self.id,  # Use the current picking ID
                    'accepted_quantity': 0.0,  # Default value
                    'rejected_quantity': 0.0,  # Default value
                    'acceptance': 'pending',  # Default value
                    'status': 'to_do',  # Set initial status to To Do
                    'check_date': fields.Datetime.now(),
                    'inspected_by': self.env.user.id,
                })
                _logger.info("Created new quality check: %s", quality_check.id)
            else:
                # If a quality check already exists for the current picking
                if quality_check.status == 'passed':
                    # If the existing quality check is passed, do not change its status
                    _logger.info("Found existing quality check in passed state: %s", quality_check.id)
                else:
                    # If the existing quality check is not passed, treat it as fresh
                    quality_check.write({
                        'status': 'to_do',  # Set status to To Do for the new picking
                        'accepted_quantity': 0.0,  # Reset accepted quantity
                        'rejected_quantity': 0.0,  # Reset rejected quantity
                        'acceptance': 'pending',  # Ensure acceptance is set to pending
                    })
                    _logger.info("Reset existing quality check for new picking: %s", quality_check.id)

            quality_checks.append(quality_check.id)
        
        self._compute_check()
        
        # Open the quality check list view
        action = self.env.ref('quality_assurance.quality_check_action').sudo()
        result = action.read()[0]
        result.pop('id', None)
        result['context'] = {}
        result['domain'] = [('id', 'in', quality_checks)]  # Show newly created checks

        return result

    def generate_quality_alert(self):
        quality_alert_model = self.env['quality.alert']
        quality_measure_model = self.env['quality.measure']

        for move in self.move_ids:
            measures = quality_measure_model.search([
                ('product_id', '=', move.product_id.id),
                ('trigger_time', '=', self.picking_type_id.id)
            ])
            if measures:
                quality_alert_model.create({
                    'name': self.env['ir.sequence'].next_by_code('quality.alert') or _('New'),
                    'product_id': move.product_id.id,
                    'picking_id': self.id,
                    'origin': self.name,
                    'company_id': self.company_id.id,
                })

    def generate_quality_check(self):
        quality_check_model = self.env['quality.check']
        for move in self.move_ids:
            quality_check_model.create({
                'product_id': move.product_id.id,
                'picking_id': self.id,
                'accepted_quantity': move.quantity_done,  # Assuming this is the quantity received
                'rejected_quantity': 0.0,  # Default value
                'acceptance': 'passed',  # Default value
                'check_date': fields.Datetime.now(),
                'inspected_by': self.env.user.id,
            })
    def action_confirm(self):
        if not self.alert_count: 
            self.generate_quality_alert()
        if not self.check_count:
            self.generate_quality_check()
        return super(StockPicking, self).action_confirm()

    def force_assign(self):
        if not self.alert_count:
            self.generate_quality_alert()
        if not self.check_count:
            self.generate_quality_check()
        return super(StockPicking, self).force_assign()

    def _action_done(self):
        todo_moves = self.mapped('move_ids').filtered(
            lambda move: move.state in ['draft', 'partially_available', 'assigned', 'confirmed']
        )

        for pick in self:
            for ops in pick.move_line_ids.filtered(lambda line: not line.move_id):
                moves = pick.move_ids.filtered(lambda move: move.product_id == ops.product_id)
                if moves:
                    ops.move_id = moves[0].id
                else:
                    new_move = self.env['stock.move'].create({
                        'name': _('New Move: ') + ops.product_id.display_name,
                        'product_id': ops.product_id.id,
                        'product_uom_qty': ops.qty_done,
                        'product_uom': ops.product_uom_id.id,
                        'location_id': pick.location_id.id,
                        'location_dest_id': pick.location_dest_id.id,
                        'picking_id': pick.id,
                    })
                    ops.move_id = new_move.id
                    new_move._action_confirm()
                    todo_moves |= new_move

        for move in todo_moves:
            alerts = self.env['quality.alert'].search([
                ('picking_id', '=', self.id),
                ('product_id', '=', move.product_id.id)
            ])
            for alert in alerts:
                if alert.final_status == 'wait':
                    raise UserError(_('There are items still in quality tests.'))
                if alert.final_status == 'fail':
                    raise UserError(_('There are items that failed the quality test.'))

            checks = self.env['quality.check'].search([
                ('product_id', '=', move.product_id.id),
                ('check_date', '>=', fields.Datetime.now())
            ])
            for check in checks:
                if check.result == 'fail':
                    raise UserError(_('There are items that failed the quality check.'))

        todo_moves._action_done()
        self.write({'date_done': fields.Datetime.now()})
        return True
    
    @api.model
    def action_view_purchase_order_products(self):
        self.ensure_one()
        purchase_order = self.env['purchase.order'].search([('picking_ids', '=', self.id)], limit=1)
        if not purchase_order:
            raise UserError(_('No associated purchase order found.'))

        return {
            'name': _('Purchase Order Products'),
            'view_type': 'form',
            'view_mode': 'list,form',
            'res_model': 'purchase.order.line',
            'domain': [('order_id', '=', purchase_order.id)],
            'context': {
                'default_purchase_order_id': purchase_order.id,
            },
            'type': 'ir.actions.act_window',
        } 
        
    # def quality_check_action(self):
    #     """Create quality check records for each product in the stock picking."""
    #     QualityCheck = self.env['quality.check']
    #     quality_checks = []

    #     for move in self.move_ids:  # Use move_ids to reference the stock moves
    #         if move.product_id:  # Ensure the product exists
    #             # Access the quantity done correctly
    #             quantity_done = move.quantity_done if hasattr(move, 'quantity_done') else move.product_uom_qty
                
    #             quality_checks.append((0, 0, {
    #                 'product_id': move.product_id.id,
    #                 'picking_id': self.id,
    #                 'accepted_quantity': quantity_done,  # Use the correct method to get the quantity done
    #                 'rejected_quantity': 0.0,  # Default value
    #                 'acceptance': 'passed',  # Default value
    #                 'check_date': fields.Datetime.now(),
    #                 'inspected_by': self.env.user.id,
    #             }))

    #     # Create quality checks in bulk
    #     if quality_checks:
    #         QualityCheck.create(quality_checks)

    #     # Open the quality check list view
    #     return {
    #         'name': _('Quality Checks'),
    #         'view_type': 'form',
    #         'view_mode': 'tree,form',
    #         'res_model': 'quality.check',
    #         'type': 'ir.actions.act_window',
    #         'domain': [('picking_id', '=', self.id)],
    #     }