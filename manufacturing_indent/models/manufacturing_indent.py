# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime


class MrpProduction(models.Model):
    """ Manufacturing Orders """
    _inherit = 'mrp.production'

    @api.depends('move_raw_ids')
    def _indent_count(self):
        for order in self:
            order.mrp_indent_order_count = self.env['mrp.indent'].search_count([('origin', '=', order.id)])

    def mrp_indent_confirm(self):
        for order in self:
            indent_ids = self.env['mrp.indent'].search([('origin', '=', order.id)])
            if not indent_ids:
                return
            for indent in indent_ids:
                if not indent.move_lines:
                    raise UserError(_("Cannot confirm indent %s: No lines found.") % indent.name)
                indent.write({'state': 'waiting_approval'})
                order.indent_state = 'waiting_approval'

    def action_before_assign(self):
        if not self.env['mrp.indent'].search([('origin', '=', self.id)]):
            self.indent_state = 'indent_created'
            indent = self.env['mrp.indent'].create({
                'origin': self.id,
                'required_date': self.date_planned_start,
                'item_for': 'mrp',
                'company_id': self.company_id.id,
            })
            self.move_raw_ids.write({'mrp_indent_id': indent.id})
        else:
            raise UserError(_("Indent already exists. Check status or wait for approval."))

    def action_cancel(self):
        self.env['mrp.indent'].search([('origin', '=', self.id)]).write({'state': 'cancel'})
        self.indent_state = 'cancel'
        return super().action_cancel()

    mrp_indent_order_count = fields.Integer(string='Indent Count', compute='_indent_count')
    indent_state = fields.Selection(
        selection=[
            ('draft', 'Not Indented'),
            ('indent_created', 'Indent Created'),
            ('waiting_approval', 'Waiting Approval'),
            ('done', 'Approved'),
            ('cancel', 'Cancelled'),
            ('reject', 'Rejected')
        ],
        string='Indent Status',
        default='draft',
        readonly=True
    )


class MrpIndent(models.Model):
    _name = 'mrp.indent'
    _description = 'Manufacturing Indent'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Define the field for button visibility
    show_indent_reject = fields.Boolean(compute='_compute_show_indent_reject')
    show_mrp_indent_inprogress = fields.Boolean(compute='_compute_show_mrp_indent_inprogress')
    show_indent_transfer = fields.Boolean(compute='_compute_show_indent_transfer')
    show_indent_transfer_move_confirm = fields.Boolean(compute='_compute_show_indent_transfer_move_confirm')


    @api.depends('state')
    def _compute_show_indent_reject(self):
        for record in self:
            record.show_indent_reject = record.state in ['waiting_approval', 'inprogress']  # Example condition

    @api.depends('state')
    def _compute_show_mrp_indent_inprogress(self):
        for record in self:
            record.show_mrp_indent_inprogress = record.state == 'waiting_approval'  # Example condition

    @api.depends('state')
    def _compute_show_indent_transfer(self):
        for record in self:
            record.show_indent_transfer = record.state in ['waiting_approval', 'inprogress']  # Example condition

    @api.depends('state')
    def _compute_show_indent_transfer_move_confirm(self):
        for record in self:
            record.show_indent_transfer_move_confirm = record.state == 'move_created'  # Example condition
            
    def action_assign(self):
        for indent in self:
            moves = indent.move_lines.filtered(lambda x: x.state in ('confirmed', 'waiting', 'assigned'))
            moves.action_assign()
            if indent.origin and indent.origin.availability == 'assigned':
                indent.write({
                    'issued_date': datetime.now(),
                    'state': 'done'
                })
                indent.origin.indent_state = 'done'

    def mrp_indent_confirm(self):
        for indent in self:
            if indent.item_for == 'mrp' and not indent.move_lines:
                raise UserError(_("Cannot confirm indent %s: No stock moves found.") % indent.name)
            elif indent.item_for == 'other' and not indent.product_lines:
                raise UserError(_("Cannot confirm indent %s: No product lines found.") % indent.name)
            indent.state = 'waiting_approval'

    def mrp_indent_inprogress(self):
        for indent in self:
            if not indent.product_lines:
                raise UserError(_("Cannot approve: No product lines."))
            indent.product_lines.action_confirm()
            indent.write({
                'state': 'inprogress',
                'issued_date': datetime.now()
            })

    def indent_reject(self):
        for indent in self:
            if indent.move_lines:
                indent.move_lines.filtered(
                    lambda x: x.state not in ('cancel', 'done')
                ).action_cancel()
            indent.write({'state': 'reject'})
            if indent.origin:
                indent.origin.action_cancel()

    def indent_transfer(self):
        for indent in self:
            if not indent.product_lines:
                raise UserError(_("Cannot transfer: No product lines."))
            for line in indent.product_lines:
                if line.product_id.type == 'service':
                    raise UserError(_("Service products cannot be transferred."))
                if not line.location_id or not line.location_dest_id:
                    raise UserError(_("Source/Destination location missing for %s.") % line.product_id.name)
                available_qty = sum(self.env['stock.quant'].search([
                    ('product_id', '=', line.product_id.id),
                    ('location_id', '=', line.location_id.id)
                ]).mapped('quantity'))
                if available_qty < line.product_uom_qty:
                    raise UserError(_("Insufficient stock for %s. Available: %s") % (line.product_id.name, available_qty))
                self.env['stock.move'].create({
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.product_uom_qty,
                    'product_uom': line.product_uom.id,
                    'name': line.product_id.name,
                    'location_id': line.location_id.id,
                    'location_dest_id': line.location_dest_id.id,
                    'origin': indent.name,
                    'mrp_indent_id': indent.id,
                })
            indent.state = 'move_created'

    def indent_transfer_move_confirm(self):
        for indent in self:
            if not indent.move_lines:
                raise UserError(_("Cannot confirm: No stock moves found."))
            indent.move_lines.filtered(
                lambda x: x.state not in ('cancel', 'done')
            )._action_done()
            indent.state = 'done'

    name = fields.Char(string='Reference', readonly=True, default=lambda self: self.env['ir.sequence'].next_by_code('mrp.indent'))
    indent_date = fields.Datetime(string='Indent Date', default=fields.Datetime.now)
    required_date = fields.Datetime(string='Required Date', required=True)
    origin = fields.Many2one('mrp.production', string='Source Document', readonly=True)
    issued_date = fields.Datetime(string ='Approval Date', readonly=True)
    issued_by = fields.Many2one('res.users', string='Approved By', readonly=True)
    requirement = fields.Selection(
        [('1', 'Ordinary'), ('2', 'Urgent')],
        string='Requirement',
        default='1'
    )
    item_for = fields.Selection(
        [('mrp', 'Produce'), ('other', 'Other')],
        string='Order For',
        default='other'
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('waiting_approval', 'Waiting Approval'),
            ('inprogress', 'In Progress'),
            ('move_created', 'Moves Created'),
            ('done', 'Done'),
            ('cancel', 'Cancelled'),
            ('reject', 'Rejected')
        ],
        string='Status',
        default='draft',
        tracking=True
    )
    move_lines = fields.One2many('stock.move', 'mrp_indent_id', string='Stock Moves')
    product_lines = fields.One2many('mrp.indent.product.lines', 'indent_id', string='Product Lines')
    description = fields.Text(string='Additional Information')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)


class IndentProductLines(models.Model):
    _name = 'mrp.indent.product.lines'
    _description = 'Indent Product Lines'

    def action_confirm(self):
        self.write({'state': 'inprogress'})

    indent_id = fields.Many2one('mrp.indent', string='Indent', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    original_product_id = fields.Many2one('product.product', string='Product to Manufacture')
    product_uom_qty = fields.Float(string='Quantity', digits='Product Unit of Measure', required=True)
    product_uom = fields.Many2one('uom.uom', string='UoM', required=True)
    location_id = fields.Many2one('stock.location', string='Source Location')
    location_dest_id = fields.Many2one('stock.location', string='Destination Location', required=True)
    delay = fields.Float(string='Lead Time')
    purpose = fields.Text(string='Purpose')
    state = fields.Selection(related='indent_id.state', string='Status', store=True)
    sequence = fields.Integer(string='Sequence')
    name = fields.Char(string='Product Name', related='product_id.name', store=True)

    @api.onchange('product_id')
    def onchange_product_id(self):
        if self.product_id:
            self.product_uom = self.product_id.uom_id.id
            self.name = self.product_id.name


class StockMove(models.Model):
    _inherit = 'stock.move'

    mrp_indent_id = fields.Many2one('mrp.indent', string='Indent Reference')