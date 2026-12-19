# -*- coding: utf-8 -*- 
from odoo import api,fields, models
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)

class PurchaseOrder(models.Model):
    _inherit = "purchase.order" 
    
    quality_check_count = fields.Integer(compute='_compute_quality_check_count', string='Quality Checks') 
    quality_check_status = fields.Selection([
        ('not_checked', 'Not Checked'),
        ('all_passed', 'All Passed'),
        ('some_failed', 'Some Failed'),
    ], compute='_compute_quality_check_status')
    
    def _create_picking(self):
        StockPicking = self.env['stock.picking']
        for order in self:
            # Check if any products in the order line are of type 'product' or 'consu'
            if any(ptype in ['product', 'consu'] for ptype in order.order_line.mapped('product_id.type')):

                pickings = order.picking_ids.filtered(lambda x: x.state not in ('done', 'cancel'))
                if not pickings:
                    # Prepare and create a new picking
                    res = order._prepare_picking()
                    picking = StockPicking.create(res)
                else:
                    picking = pickings[0]
                
                # Create and confirm stock moves
                moves = order.order_line._create_stock_moves(picking)
                moves = moves.filtered(lambda x: x.state not in ('done', 'cancel'))._action_confirm()

                # Update sequence for moves
                for seq, move in enumerate(sorted(moves, key=lambda move: move.date), start=1):
                    move.sequence = seq * 5

                # Assign the moves
                moves._action_assign()

                # Generate quality alerts for the picking
                if hasattr(picking, 'generate_quality_alert'):
                    picking.generate_quality_alert()

                # Create quality checks for the products in the picking
                self.create_quality_checks(picking)

                # Corrected message_post call
                picking.message_post(
                    body="This is a message related to the order.",  # Add appropriate message body
                    message_type='notification',  # Specify the message type
                    subtype_id=self.env.ref('mail.mt_note').id,  # Set the subtype
                    partner_ids=[order.partner_id.id],  # Optional: add recipients if needed
                )

        return True
    
    def _compute_quality_check_count(self):
        for order in self:
            checks = self.env['quality.check'].search([('picking_id.purchase_id', '=', order.id)])
            order.quality_check_count = len(checks)

    def action_open_quality_check(self):
        QualityCheck = self.env['quality.check']
        quality_checks = []

        # Ensure there is at least one picking associated with the purchase order
        if not self.picking_ids:
            raise UserError("No picking found for this purchase order.")

        for line in self.order_line:
            # Check if a quality check already exists for this product and picking
            quality_check = QualityCheck.search([
                ('product_id', '=', line.product_id.id),
                ('picking_id', '=', self.picking_ids[0].id)
            ], limit=1)

            if not quality_check:
                # Create a new quality check record if it doesn't exist
                quality_check = QualityCheck.create({
                    'product_id': line.product_id.id,
                    'picking_id': self.picking_ids[0].id,  # Assuming the first picking
                    'accepted_quantity': 0.0,  # Default value
                    'rejected_quantity': 0.0,  # Default value
                    'acceptance': 'pending',  # Default value
                    'status': 'to_do',  # Set initial status to To Do
                    'check_date': fields.Datetime.now(),
                    'inspected_by': self.env.user.id,
                })
                _logger.info("Created new quality check: %s", quality_check.id)
            else:
                _logger.info("Found existing quality check: %s", quality_check.id)

            quality_checks.append(quality_check.id)

        # Update the quality check count
        self._compute_quality_check_count()

        # Open the quality check list view
        action = self.env.ref('quality_assurance.quality_check_action').sudo()
        result = action.read()[0]
        result.pop('id', None)
        result['context'] = {}
        result['domain'] = [('id', 'in', quality_checks)]  # Show newly created checks

        return result                                                                                                                                                                                                                                                                                 
    
    def _compute_quality_check_status(self):
        for order in self:
            checks = self.env['quality.check'].search([('picking_id.purchase_id', '=', order.id)])
            if all(check.acceptance == 'passed' for check in checks):
                order.quality_check_status = 'all_passed'
            elif any(check.acceptance == 'failed' for check in checks):
                order.quality_check_status = 'some_failed'
            else:
                order.quality_check_status = 'not_checked'
                
                
                
    # def action_open_quality_check(self):
    #     """Open the Quality Check module for the selected Purchase Order."""
    #     product_ids = self.order_line.mapped('product_id').ids  # Get product IDs from order lines
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Quality Check',
    #         'res_model': 'quality.check.wizard',
    #         'view_mode': 'form',
    #         'target': 'new',
    #         'context': {
    #             'default_purchase_order_id': self.id,
    #             'default_product_ids': product_ids,  # Pass product IDs to the wizard
    #         },
    #     }
        
    
    # def action_open_quality_check(self):
    #     product_ids= self._order_field_to_sql
    #     return {
    #         'type':'ir.action.window',
    #         'name':'quality_check',
    #         'view mode':'list',
    #         'target':'new',  
    #     }

    def create_quality_checks(self, picking):
        QualityCheck = self.env['quality.check']
        for line in self.order_line:
            QualityCheck.create({
                'product_id': line.product_id.id,
                'picking_id': picking.id,
                'accepted_quantity': 0.0,  # Default value, can be updated later
                'rejected_quantity': 0.0,  # Default value, can be updated later
                'acceptance': 'passed',  # Default value, can be updated later
            })

    # def action_view_purchase_order_products(self):
    #     self.ensure_one()
    #     return {
    #         'name': 'Purchase Order Products',
    #         'view_type': 'form',
    #         'view_mode': 'list,form',
    #         'res_model': 'purchase.order.line',
    #         'domain': [('order_id', '=', self.id)],
    #         'context': {
    #             'default_purchase_order_id': self.id,
    #         },
    #         'type': 'ir.actions.act_window',
    #     }


# class PurchaseOrderLine(models.Model):
#     _inherit = 'purchase.order.line'

#     def action_open_quality_check(self):
#         self.ensure_one()
#         # Get the purchase order associated with this line
#         purchase_order = self.order_id
        
#         # Get all the products in the purchase order
#         product_ids = self.mapped('product_id')

#         # Return an action to open the quality check form
#         return {
#             'name': 'Quality Checks for Purchase Order',
#             'view_type': 'form',
#             'view_mode': 'tree,form',
#             'res_model': 'quality.check',
#             'domain': [('product_id', 'in', product_ids.ids)],
#             'context': {
#                 'default_purchase_order_id': purchase_order.id,
#                 'default_product_id': product_ids.ids,
#             },
#             'type': 'ir.actions.act_window',
#         }