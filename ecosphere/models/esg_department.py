# -*- coding: utf-8 -*-
from odoo import api, fields, models


class EsgDepartment(models.Model):
    _name = 'esg.department'
    _description = 'ESG Department'
    _parent_name = 'parent_id'
    _parent_store = True
    _rec_name = 'name'
    _order = 'name'

    name = fields.Char(required=True)
    code = fields.Char(required=True, copy=False)
    head_id = fields.Many2one('hr.employee', string='Department Head')
    parent_id = fields.Many2one('esg.department', string='Parent Department', ondelete='cascade')
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many('esg.department', 'parent_id', string='Sub-departments')
    hr_department_id = fields.Many2one(
        'hr.department', string='Linked HR Department',
        help="Optional link to a standard HR department. The ESG department "
             "remains the ownership unit for ESG scoring.")
    employee_ids = fields.One2many('hr.employee', 'esg_department_id', string='Employees')
    employee_count = fields.Integer(compute='_compute_employee_count', string='# Employees')
    active = fields.Boolean(default=True)

    _code_uniq = models.Constraint(
        'unique(code)',
        'The department code must be unique.',
    )

    @api.depends('employee_ids')
    def _compute_employee_count(self):
        # sudo so counting never gets rerouted to hr.employee.public (which has
        # no esg_department_id) when a non-HR ESG user views departments.
        data = self.env['hr.employee'].sudo()._read_group(
            [('esg_department_id', 'in', self.ids)],
            ['esg_department_id'], ['__count'])
        mapped = {dept.id: count for dept, count in data}
        for record in self:
            record.employee_count = mapped.get(record.id, 0)

    @api.depends('name', 'code')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.code}] {record.name}" if record.code else record.name
