# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafCommittee(models.Model):
    _name = "awqaf.committee"
    _description = "لجنة الوقف"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "display_name"
    _order = "waqf_id, create_date desc, id desc"

    name = fields.Char("اسم اللجنة", required=True, tracking=True, index=True)
    waqf_id = fields.Many2one(
        "awqaf.waqf", string="الوقف",
        required=True, ondelete="cascade", tracking=True, index=True
    )
    display_name = fields.Char("الاسم", compute="_compute_display_name", store=True)
    active = fields.Boolean("نشط", default=True, tracking=True)
    start_date = fields.Date("تاريخ البداية", tracking=True)
    end_date = fields.Date("تاريخ النهاية", tracking=True)

    member_ids = fields.One2many("awqaf.committee.member", "committee_id", string="أعضاء اللجنة")
    chair_partner_id = fields.Many2one(
        "res.partner", string="رئيس اللجنة (حالي)",
        compute="_compute_chair", store=True, index=True
    )
    meeting_ids = fields.One2many("awqaf.committee.meeting", "committee_id", string="الاجتماعات")

    quorum = fields.Integer(
        "النصاب (عدد الحضور)",
        help="الحد الأدنى من الأعضاء اللازم لصحة الاجتماعات",
        default=2
    )

    # تاريخياً كان يُستخدم، أبقيناه للرجعية فقط
    decision_sequence = fields.Integer("عداد القرارات (مهجور)", default=0, readonly=True)

    _sql_constraints = [
        ("committee_uniq_name_per_waqf",
         "unique(name, waqf_id)",
         "اسم اللجنة مكرر لهذا الوقف."),
    ]

    @api.depends('name', 'waqf_id')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} / {rec.waqf_id.display_name}" if rec.waqf_id else (rec.name or "/")

    @api.depends_context('active_test')
    @api.depends('member_ids.role', 'member_ids.active', 'member_ids.partner_id')
    def _compute_chair(self):
        for rec in self:
            chair = rec.member_ids.filtered(lambda m: m.active and m.role == 'chair')[:1]
            rec.chair_partner_id = chair.partner_id.id if chair else False

    @api.constrains('member_ids')
    def _check_one_active_chair(self):
        for rec in self:
            chairs = rec.member_ids.filtered(lambda m: m.active and m.role == 'chair')
            if len(chairs) > 1:
                raise ValidationError(_("يجب ألا يتجاوز عدد 'رئيس اللجنة' النشط واحدًا لكل لجنة."))

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for rec in self:
            if rec.start_date and rec.end_date and rec.start_date > rec.end_date:
                raise ValidationError(_("تاريخ نهاية اللجنة يجب أن يكون بعد أو يساوي تاريخ البداية."))

    # إنشاء sequence خاص بكل لجنة عند الإنشاء
    @api.model
    def create(self, vals):
        committee = super().create(vals)
        seq_code = committee._sequence_code()
        existing_seq = self.env['ir.sequence'].sudo().search([('code', '=', seq_code)], limit=1)
        if not existing_seq:
            self.env['ir.sequence'].sudo().create({
                'name': f"Committee Decisions - {committee.display_name}",
                'code': seq_code,
                'implementation': 'no_gap',
                'prefix': f"{committee.name}/",
                'padding': 3,
                'number_increment': 1,
            })
        return committee

    def _sequence_code(self):
        self.ensure_one()
        return f"awqaf.committee.decision.{self.id}"

    def next_decision_code(self):
        self.ensure_one()
        return self.env['ir.sequence'].sudo().next_by_code(self._sequence_code()) or "/"

    # زر أرشفة/تنشيط اختياري (مستخدم في الفيو)
    def toggle_active(self):
        for rec in self:
            rec.active = not rec.active

    def name_get(self):
        result = []
        for rec in self:
            name = rec.display_name or rec.name
            result.append((rec.id, name))
        return result
