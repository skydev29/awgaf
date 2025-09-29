# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, date
from dateutil.relativedelta import relativedelta


class employee_loan(models.Model):
    _name = 'employee.loan'
    _description = 'Loan of an Employee'
    _inherit = 'mail.thread'
    _order = 'name desc'

    loan_state = [
        ('draft', 'Draft'),
        ('request', 'Submit Request'),
        ('dep_approval', 'Department Approval'),
        ('hr_approval', 'HR Approval'),
        ('paid', 'Paid'),
        ('done', 'Done'),
        ('close', 'Close'),
        ('reject', 'Reject'),
        ('cancel', 'Cancel')
    ]

    # ---------------- Defaults ----------------
    @api.model
    def _get_employee(self):
        return self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)

    @api.model
    def _get_default_user(self):
        return self.env.user

    # ---------------- Helpers ----------------
    def _send_template(self, xmlid, email_to):
        """إرسال آمن لقالب بريد عبر xmlid دون تعديل سجل القالب."""
        self.ensure_one()
        tpl = self.env.ref(xmlid, raise_if_not_found=False)
        if not tpl:
            raise UserError(_("Email template not found: %s") % xmlid)
        if email_to:
            tpl.send_mail(self.id, force_send=True, email_values={'email_to': email_to})

    # ---------------- Mail: Send details ----------------
    def send_loan_detail(self):
        self.ensure_one()
        if self.employee_id and self.employee_id.work_email:
            # استخدم XMLID كاملًا مع اسم الموديول
            tpl = self.env.ref('dev_hr_loan.dev_employee_loan_detail_send_mail', raise_if_not_found=False)
            if tpl:
                tpl.send_mail(self.id, force_send=True, email_values={'email_to': self.employee_id.work_email})
        return True

    # ---------------- Computes ----------------
    @api.depends('start_date', 'term')
    def _get_end_date(self):
        for loan in self:
            end_date = False
            if loan.start_date and loan.term:
                start_date = loan.start_date
                end_date = start_date + relativedelta(months=loan.term)
            loan.end_date = end_date

    name = fields.Char('Name', default='/', copy=False, tracking=True)
    state = fields.Selection(loan_state, string='State', default='draft', tracking=True)

    employee_id = fields.Many2one('hr.employee', default=_get_employee, required=True, tracking=True)
    department_id = fields.Many2one('hr.department', string='Department')
    hr_manager_id = fields.Many2one('hr.employee', string='Hr Manager')
    manager_id = fields.Many2one('hr.employee', string='Department Manager', required=True)
    job_id = fields.Many2one('hr.job', string="Job Position")

    date = fields.Date('Date', default=fields.Date.today())
    start_date = fields.Date('Start Date', default=fields.Date.today(), required=True)
    end_date = fields.Date('End Date', compute='_get_end_date')
    term = fields.Integer('Term', required=True)
    loan_type_id = fields.Many2one('employee.loan.type', string='Type', required=True)

    payment_method = fields.Selection([('by_payslip', 'By Payslip')], string='Payment Method', default='by_payslip', required=True)

    loan_amount = fields.Float('Loan Amount', required=True)
    paid_amount = fields.Float('Paid Amount', compute='get_paid_amount')
    remaing_amount = fields.Float('Remaing Amount', compute='get_remaing_amount')
    installment_amount = fields.Float('Installment Amount', compute='get_installment_amount')
    loan_url = fields.Char('URL', compute='get_loan_url')
    user_id = fields.Many2one('res.users', default=_get_default_user)

    is_apply_interest = fields.Boolean('Apply Interest')
    interest_type = fields.Selection([('liner', 'Liner'), ('reduce', 'Reduce')], string='Interest Type')
    interest_rate = fields.Float(string='Interest Rate')
    interest_amount = fields.Float('Interest Amount', compute='get_interest_amount')

    installment_lines = fields.One2many('installment.line', 'loan_id', string='Installments')
    notes = fields.Text('Reason', required=True)
    is_close = fields.Boolean('IS close', compute='is_ready_to_close')
    move_id = fields.Many2one('account.move', string='Journal Entry')

    loan_document_line_ids = fields.One2Many = fields.One2many('dev.loan.document', 'loan_id')
    installment_count = fields.Integer(compute='get_interest_count')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.user.company_id)

    @api.depends('installment_lines')
    def get_interest_count(self):
        for loan in self:
            loan.installment_count = len(loan.installment_lines) if loan.installment_lines else 0

    @api.onchange('term', 'interest_rate', 'interest_type')
    def onchange_term_interest_type(self):
        if self.loan_type_id:
            self.term = self.loan_type_id.loan_term
            self.interest_rate = self.loan_type_id.interest_rate
            self.interest_type = self.loan_type_id.interest_type

    @api.depends('remaing_amount', 'state')
    def is_ready_to_close(self):
        for loan in self:
            loan.is_close = bool(loan.remaing_amount <= 0 and loan.state == 'done')

    @api.depends('installment_lines')
    def get_paid_amount(self):
        for loan in self:
            amt = 0.0
            for line in loan.installment_lines:
                if line.is_paid:
                    amt += line.ins_interest if getattr(line, 'is_skip', False) else line.total_installment
            loan.paid_amount = amt

    def compute_installment(self):
        vals = []
        for i in range(0, self.term):
            ins_date = (self.start_date or date.today()) + relativedelta(months=i)
            amount = self.loan_amount
            interest_amount = 0.0
            ins_interest_amount = 0.0
            if self.is_apply_interest:
                # Linear: فائدة إجمالية موزعة بالتساوي
                interest_amount = (amount * (self.term / 12.0) * self.interest_rate) / 100.0 if self.interest_rate and amount else 0.0
                if self.interest_type == 'reduce' and self.interest_rate and self.loan_amount and self.installment_amount:
                    # Reducing: فائدة على الرصيد المتناقص
                    base_amount = self.loan_amount - (self.installment_amount * i)
                    interest_amount = (base_amount * (self.term / 12.0) * self.interest_rate) / 100.0
                ins_interest_amount = (interest_amount / self.term) if self.term else 0.0

            vals.append((0, 0, {
                'name': 'INS - ' + (self.name or '/') + ' - ' + str(i + 1),
                'employee_id': self.employee_id.id if self.employee_id else False,
                'date': ins_date,
                'amount': amount,
                'interest': interest_amount,
                'installment_amt': self.installment_amount,
                'ins_interest': ins_interest_amount,
            }))

        if self.installment_lines:
            self.installment_lines.unlink()
        self.installment_lines = vals

    @api.depends('paid_amount', 'loan_amount', 'interest_amount')
    def get_remaing_amount(self):
        for loan in self:
            loan.remaing_amount = (loan.loan_amount + loan.interest_amount) - loan.paid_amount

    @api.depends('loan_amount', 'interest_rate', 'is_apply_interest', 'interest_type', 'installment_lines.ins_interest', 'term', 'remaing_amount')
    def get_interest_amount(self):
        for loan in self:
            amt = 0.0
            if loan.is_apply_interest and loan.interest_rate and loan.loan_amount:
                if loan.interest_type == 'liner':
                    amt = (loan.loan_amount * (loan.term / 12.0) * loan.interest_rate) / 100.0
                elif loan.interest_type == 'reduce':
                    # مجموع الفوائد المحسوبة على مستوى القسط (إن وُجدت)
                    if loan.installment_lines:
                        amt = sum(loan.installment_lines.mapped('ins_interest'))
                    else:
                        # احتياط: تقدير تقريبي
                        amt = (loan.remaing_amount * (loan.term / 12.0) * loan.interest_rate) / 100.0
            loan.interest_amount = amt

    @api.onchange('interest_type', 'interest_rate')
    def onchange_interest_rate_type(self):
        if self.interest_type and self.is_apply_interest and self.loan_type_id:
            if self.interest_rate != self.loan_type_id.interest_rate:
                self.interest_rate = self.loan_type_id.interest_rate
            if self.interest_type != self.loan_type_id.interest_type:
                self.interest_type = self.loan_type_id.interest_type

    def get_loan_url(self):
        for loan in self:
            ir_param = self.env['ir.config_parameter'].sudo()
            base_url = ir_param.get_param('web.base.url')
            action = self.env.ref('dev_hr_loan.action_employee_loan', raise_if_not_found=False)
            menu = self.env.ref('dev_hr_loan.menu_employee_loan', raise_if_not_found=False)
            action_id = action.id if action else ''
            menu_id = menu.id if menu else ''
            if base_url:
                base_url += '/web#id=%s&action=%s&model=%s&view_type=form&cids=&menu_id=%s' % (
                    loan.id, action_id, 'employee.loan', menu_id)
            loan.loan_url = base_url

    @api.depends('term', 'loan_amount')
    def get_installment_amount(self):
        for loan in self:
            loan.installment_amount = (loan.loan_amount / loan.term) if loan.loan_amount and loan.term else 0.0

    @api.constrains('employee_id')
    def _check_loan(self):
        for rec in self:
            now = datetime.now()
            year = now.year
            s_date = '%s-01-01' % year
            e_date = '%s-12-31' % year
            loan_ids = self.search([
                ('employee_id', '=', rec.employee_id.id),
                ('date', '<=', e_date),
                ('date', '>=', s_date),
                ('id', '!=', rec.id)
            ])
            loan = len(loan_ids)
            if getattr(rec.employee_id, 'loan_request', False) and loan >= rec.employee_id.loan_request:
                raise ValidationError(_("You can create maximum %s loan") % rec.employee_id.loan_request)

    @api.constrains('loan_amount', 'term', 'loan_type_id', 'employee_id.loan_request')
    def _check_loan_amount_term(self):
        for loan in self:
            if loan.loan_amount <= 0:
                raise ValidationError(_("Loan Amount must be greater 0.00"))
            elif loan.loan_type_id and loan.loan_amount > loan.loan_type_id.loan_limit:
                raise ValidationError(_("Your can apply only %s amount loan") % loan.loan_type_id.loan_limit)

            if loan.term <= 0:
                raise ValidationError(_("Loan Term must be greater 0.00"))
            elif loan.loan_type_id and loan.term > loan.loan_type_id.loan_term:
                raise ValidationError(_("Loan Term Limit for Your loan is %s months") % loan.loan_type_id.loan_term)

    @api.onchange('loan_type_id')
    def _onchange_loan_type(self):
        if self.loan_type_id:
            self.term = self.loan_type_id.loan_term
            self.is_apply_interest = self.loan_type_id.is_apply_interest
            if self.is_apply_interest:
                self.interest_rate = self.loan_type_id.interest_rate
                self.interest_type = self.loan_type_id.interest_type
            else:
                self.interest_rate = 0.0
                self.interest_type = False

    # ---------------- Onchange employee (إزالة الفواصل التي كانت تُنتج tuples) ----------------
    @api.onchange('employee_id')
    def onchange_employee_id(self):
        if self.employee_id:
            self.department_id = self.employee_id.department_id.id if self.employee_id.department_id else False
            self.manager_id = (
                self.employee_id.department_id.manager_id.id
                if (self.employee_id.department_id and self.employee_id.department_id.manager_id)
                else (self.employee_id.parent_id.id if self.employee_id.parent_id else False)
            )
            self.job_id = self.employee_id.job_id.id if self.employee_id.job_id else False

    # ---------------- Emails: flows ----------------
    def action_send_request(self):
        self.ensure_one()
        if not self.manager_id:
            raise ValidationError(_('Please Select Department manager'))

        self.state = 'request'
        if not self.installment_lines:
            self.compute_installment()

        if self.manager_id and self.manager_id.work_email:
            self._send_template('dev_hr_loan.dev_dep_manager_request', self.manager_id.work_email)
        return True

    def get_hr_manager_email(self):
        grp = self.env.ref('hr.group_hr_manager', raise_if_not_found=False)
        if not grp:
            return ''
        employees = self.env['hr.employee'].search([('user_id', 'in', grp.users.ids)])
        emails = [e.work_email for e in employees if e.work_email]
        return ','.join(emails)

    def dep_manager_approval_loan(self):
        self.ensure_one()
        self.state = 'dep_approval'
        email = self.get_hr_manager_email()
        if email:
            self._send_template('dev_hr_loan.dev_hr_manager_request', email)
        return True

    def hr_manager_approval_loan(self):
        self.ensure_one()
        self.state = 'hr_approval'
        employee_id = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
        self.hr_manager_id = employee_id.id if employee_id else False
        if self.employee_id.work_email:
            self._send_template('dev_hr_loan.hr_manager_confirm_loan', self.employee_id.work_email)
        return True

    def dep_manager_reject_loan(self):
        self.ensure_one()
        self.state = 'reject'
        if self.employee_id.work_email:
            self._send_template('dev_hr_loan.dep_manager_reject_loan', self.employee_id.work_email)
        return True

    def action_close_loan(self):
        self.ensure_one()
        self.state = 'close'
        if self.employee_id.work_email and self.hr_manager_id:
            self._send_template('dev_hr_loan.hr_manager_closed_loan', self.employee_id.work_email)
        return True

    def hr_manager_reject_loan(self):
        self.ensure_one()
        self.state = 'reject'
        employee_id = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
        self.hr_manager_id = employee_id.id if employee_id else False
        if self.employee_id.work_email:
            self._send_template('dev_hr_loan.hr_manager_reject_loan', self.employee_id.work_email)
        return True

    # ---------------- Workflow ----------------
    def cancel_loan(self):
        self.state = 'cancel'

    def set_to_draft(self):
        self.state = 'draft'
        self.hr_manager_id = False

    def paid_loan(self):
        if not self.employee_id.address_home_id:
            raise ValidationError(_('Employee Private Address is not selected in Employee Form !!!'))

        self.state = 'paid'
        vals = {
            'date': self.date,
            'ref': self.name,
            'journal_id': self.loan_type_id.journal_id.id if self.loan_type_id and self.loan_type_id.journal_id else False,
            'company_id': self.env.user.company_id.id,
            # 'move_type': 'entry',  # إذا أردت ضمان النوع في v15
        }
        acc_move_id = self.env['account.move'].create(vals)
        if acc_move_id:
            lst = []
            # قرض (دائن على حساب القرض)
            lst.append((0, 0, {
                'account_id': self.loan_type_id.loan_account.id if self.loan_type_id and self.loan_type_id.loan_account else False,
                'partner_id': self.employee_id.address_home_id.id if self.employee_id.address_home_id else False,
                'name': self.name,
                'credit': self.loan_amount or 0.0,
                'move_id': acc_move_id.id,
            }))
            # فائدة (إن وجدت)
            if self.interest_amount:
                lst.append((0, 0, {
                    'account_id': self.loan_type_id.interest_account.id if self.loan_type_id and self.loan_type_id.interest_account else False,
                    'partner_id': self.employee_id.address_home_id.id if self.employee_id.address_home_id else False,
                    'name': '%s - %s' % (self.name, 'Interest'),
                    'credit': self.interest_amount or 0.0,
                    'move_id': acc_move_id.id,
                }))
            # الطرف المدين (دائن الموظف/المورد)
            credit_account = False
            if self.employee_id.address_home_id and self.employee_id.address_home_id.property_account_payable_id:
                credit_account = self.employee_id.address_home_id.property_account_payable_id.id
            debit_amount = (self.loan_amount or 0.0) + (self.interest_amount or 0.0)
            lst.append((0, 0, {
                'account_id': credit_account or False,
                'partner_id': self.employee_id.address_home_id.id if self.employee_id.address_home_id else False,
                'name': '/',
                'debit': debit_amount or 0.0,
                'move_id': acc_move_id.id,
            }))

            acc_move_id.line_ids = lst
            self.move_id = acc_move_id.id

    def view_journal_entry(self):
        if self.move_id:
            return {
                'view_mode': 'form',
                'res_id': self.move_id.id,
                'res_model': 'account.move',
                'view_type': 'form',
                'type': 'ir.actions.act_window',
            }

    def action_done_loan(self):
        self.state = 'done'

    # ---------------- ORM ----------------
    @api.model
    def create(self, vals):
        if vals.get('name', '/') == '/':
            vals['name'] = self.env['ir.sequence'].next_by_code('employee.loan') or '/'
        return super(employee_loan, self).create(vals)

    def copy(self, default=None):
        default = dict(default or {})
        default['name'] = '/'
        return super(employee_loan, self).copy(default=default)

    def unlink(self):
        for loan in self:
            if loan.state != 'draft':
                raise ValidationError(_('Loan delete in draft state only !!!'))
        return super(employee_loan, self).unlink()

    def action_view_loan_installment(self):
        action = self.env.ref('dev_hr_loan.action_installment_line').read()[0]
        installment = self.mapped('installment_lines')
        if len(installment) > 1:
            action['domain'] = [('id', 'in', installment.ids)]
        elif installment:
            action['views'] = [(self.env.ref('dev_hr_loan.view_loan_emi_form').id, 'form')]
            action['res_id'] = installment.id
        return action
