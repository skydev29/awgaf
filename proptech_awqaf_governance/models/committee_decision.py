# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafCommitteeDecision(models.Model):
    _name = "awqaf.committee.decision"
    _description = "قرار لجنة الوقف"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "create_date desc, id desc"

    name = fields.Char("رقم القرار/العنوان", required=True, tracking=True, index=True)
    committee_id = fields.Many2one(
        "awqaf.committee", string="اللجنة",
        required=True, ondelete="cascade", index=True, tracking=True
    )
    waqf_id = fields.Many2one(related="committee_id.waqf_id", string="الوقف", store=True, readonly=True)
    meeting_id = fields.Many2one(
        "awqaf.committee.meeting", string="الاجتماع",
        ondelete="set null", index=True,
        domain="[('committee_id', '=', committee_id)]"
    )

    description = fields.Text("تفاصيل القرار")
    attachment_ids = fields.Many2many("ir.attachment", string="مرفقات")

    state = fields.Selection(
        [('draft', 'مسودة'), ('approved', 'معتمد'), ('rejected', 'مرفوض')],
        string="الحالة", default='draft', tracking=True, index=True
    )

    vote_ids = fields.One2many("awqaf.decision.vote", "decision_id", string="الأصوات")
    yes_count = fields.Integer("موافق", compute="_compute_votes", store=False)
    no_count = fields.Integer("غير موافق", compute="_compute_votes", store=False)
    abstain_count = fields.Integer("امتناع", compute="_compute_votes", store=False)

    @api.depends('vote_ids.vote')
    def _compute_votes(self):
        for rec in self:
            rec.yes_count = len(rec.vote_ids.filtered(lambda v: v.vote == 'yes'))
            rec.no_count = len(rec.vote_ids.filtered(lambda v: v.vote == 'no'))
            rec.abstain_count = len(rec.vote_ids.filtered(lambda v: v.vote == 'abstain'))

    @api.constrains('meeting_id', 'committee_id')
    def _check_meeting_committee_match(self):
        for rec in self:
            if rec.meeting_id and rec.meeting_id.committee_id != rec.committee_id:
                raise ValidationError(_("اللجنة في القرار يجب أن تطابق لجنة الاجتماع المحدد."))

    @api.model
    def create(self, vals):
        # استنتاج اللجنة من الاجتماع إن لم تُمرّر
        meeting_id = vals.get('meeting_id')
        if meeting_id and not vals.get('committee_id'):
            meeting = self.env['awqaf.committee.meeting'].browse(meeting_id)
            vals['committee_id'] = meeting.committee_id.id

        # ترقيم تلقائي آمن عبر ir.sequence
        if not vals.get('name') and vals.get('committee_id'):
            committee = self.env['awqaf.committee'].browse(vals['committee_id'])
            vals['name'] = committee.next_decision_code()
        return super().create(vals)

    def action_approve(self):
        for rec in self:
            if rec.meeting_id and not rec.meeting_id.quorum_ok:
                raise ValidationError(_("لا يمكن اعتماد القرار لأن النصاب غير مكتمل للاجتماع المرتبط."))
            rec.state = 'approved'

    def action_reject(self):
        self.write({'state': 'rejected'})
