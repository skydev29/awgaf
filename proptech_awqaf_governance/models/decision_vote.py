# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafDecisionVote(models.Model):
    _name = "awqaf.decision.vote"
    _description = "تصويت قرار لجنة الوقف"
    _order = "id asc"

    decision_id = fields.Many2one(
        "awqaf.committee.decision", string="القرار",
        required=True, ondelete="cascade", index=True
    )
    committee_id = fields.Many2one(related="decision_id.committee_id", string="اللجنة", store=True, readonly=True)
    member_id = fields.Many2one(
        "awqaf.committee.member", string="العضو",
        required=True, ondelete="restrict", index=True,
        domain="[('committee_id', '=', committee_id), ('active', '=', True)]"
    )
    vote = fields.Selection(
        [('yes', 'موافق'), ('no', 'غير موافق'), ('abstain', 'امتناع')],
        string="التصويت", required=True, index=True
    )
    note = fields.Char("ملاحظة")

    _sql_constraints = [
        ("uniq_vote_per_member",
         "unique(decision_id, member_id)",
         "لا يمكن للعضو التصويت مرتين على نفس القرار."),
    ]

    @api.constrains('member_id', 'committee_id')
    def _check_member_committee(self):
        for rec in self:
            if rec.member_id and rec.committee_id and rec.member_id.committee_id != rec.committee_id:
                raise ValidationError(_("المصوّت يجب أن يكون عضوًا في نفس لجنة القرار."))

    @api.constrains('member_id')
    def _check_member_active(self):
        for rec in self:
            if rec.member_id and not rec.member_id.active:
                raise ValidationError(_("لا يمكن لعضو غير نشط الإدلاء بصوت."))
