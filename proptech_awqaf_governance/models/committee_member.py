# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafCommitteeMember(models.Model):
    _name = "awqaf.committee.member"
    _description = "عضو لجنة الوقف"
    _order = "role desc, start_date asc, id asc"

    committee_id = fields.Many2one(
        "awqaf.committee", string="اللجنة",
        required=True, ondelete="cascade", index=True
    )
    partner_id = fields.Many2one(
        "res.partner", string="العضو",
        required=True, index=True
    )
    role = fields.Selection(
        [('member', 'عضو'), ('chair', 'رئيس لجنة')],
        string="الدور", required=True, default='member', index=True
    )
    start_date = fields.Date("تاريخ البداية", index=True)
    end_date = fields.Date("تاريخ النهاية", index=True)
    active = fields.Boolean("نشط", default=True, index=True)
    notes = fields.Char("ملاحظات")

    _sql_constraints = [
        ("uniq_member_per_committee",
         "unique(committee_id, partner_id)",
         "تم تكرار نفس العضو داخل اللجنة."),
    ]

    @api.constrains('start_date', 'end_date')
    def _check_member_dates(self):
        for rec in self:
            if rec.start_date and rec.end_date and rec.start_date > rec.end_date:
                raise ValidationError(_("تاريخ نهاية العضو يجب أن يكون بعد أو يساوي تاريخ البداية."))

    @api.constrains('start_date', 'end_date', 'committee_id')
    def _check_member_within_committee_range(self):
        for rec in self:
            c = rec.committee_id
            if c.start_date and rec.start_date and rec.start_date < c.start_date:
                raise ValidationError(_("تاريخ بداية العضو يجب أن لا يسبق تاريخ بداية اللجنة."))
            if c.end_date and rec.end_date and rec.end_date > c.end_date:
                raise ValidationError(_("تاريخ نهاية العضو يجب أن لا يتجاوز تاريخ نهاية اللجنة."))
