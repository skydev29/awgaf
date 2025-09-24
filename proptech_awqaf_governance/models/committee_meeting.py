# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafCommitteeMeeting(models.Model):
    _name = "awqaf.committee.meeting"
    _description = "اجتماع لجنة الوقف"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "date desc, id desc"

    name = fields.Char("اسم الاجتماع", required=True, tracking=True, index=True)
    committee_id = fields.Many2one(
        "awqaf.committee", string="اللجنة",
        required=True, ondelete="cascade", index=True, tracking=True
    )
    waqf_id = fields.Many2one(related="committee_id.waqf_id", string="الوقف", store=True, readonly=True)

    date = fields.Datetime("التاريخ والوقت", required=True, tracking=True, index=True)
    location = fields.Char("الموقع")
    agenda = fields.Text("جدول الأعمال")

    attendee_ids = fields.Many2many(
        "awqaf.committee.member", "awqaf_meeting_member_rel",
        "meeting_id", "member_id", string="الحضور",
        domain="[('committee_id', '=', committee_id), ('active', '=', True)]"
    )

    quorum_ok = fields.Boolean("النصاب مكتمل", compute="_compute_quorum", store=False)
    decision_ids = fields.One2many("awqaf.committee.decision", "meeting_id", string="القرارات")

    @api.depends('attendee_ids', 'committee_id.quorum')
    def _compute_quorum(self):
        for rec in self:
            active_attendees = rec.attendee_ids.filtered(lambda m: m.active)
            rec.quorum_ok = len(active_attendees) >= (rec.committee_id.quorum or 0)

    @api.constrains('date', 'committee_id')
    def _check_meeting_date_in_committee_range(self):
        for rec in self:
            c = rec.committee_id
            if rec.date and c.start_date and rec.date.date() < c.start_date:
                raise ValidationError(_("تاريخ الاجتماع لا يجب أن يسبق تاريخ بداية اللجنة."))
            if rec.date and c.end_date and rec.date.date() > c.end_date:
                raise ValidationError(_("تاريخ الاجتماع لا يجب أن يتجاوز تاريخ نهاية اللجنة."))

    @api.constrains('attendee_ids', 'committee_id')
    def _check_attendees_same_committee(self):
        for rec in self:
            invalid = rec.attendee_ids.filtered(lambda m: m.committee_id != rec.committee_id)
            if invalid:
                raise ValidationError(_("جميع الحضور يجب أن يكونوا أعضاء في نفس اللجنة."))
