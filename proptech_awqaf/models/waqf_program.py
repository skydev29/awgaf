from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafWaqfProgram(models.Model):
    _name = "awqaf.waqf.program"
    _description = "توزيعات الوقف على البرامج"

    waqf_id = fields.Many2one("awqaf.waqf", string="الوقف", required=True, ondelete="cascade")
    program_id = fields.Many2one("awqaf.program", string="البرنامج", required=True)
    allocation_percent = fields.Float("نسبة التخصيص (%)", required=True)
    analytic_account_id = fields.Many2one("account.analytic.account", string="تحليلي البرنامج (اختياري)")
    waqf_type = fields.Selection(related="waqf_id.waqf_type", store=True)
    active = fields.Boolean(default=True)


    def name_get(self):
        result = []
        for rec in self:
            name = f"{rec.waqf_id.name or ''} / {rec.program_id.name or ''}"
            if rec.allocation_percent:
                name += f" ({rec.allocation_percent}%)"
            result.append((rec.id, name))
        return result

    _sql_constraints = [
        ("waqf_program_unique", "unique(waqf_id, program_id)", "تم تكرار نفس البرنامج لنفس الوقف."),
    ]

    @api.constrains("allocation_percent")
    def _check_percent_range(self):
        for rec in self:
            if not (0 <= rec.allocation_percent <= 100):
                raise ValidationError(_("نسبة التخصيص يجب أن تكون بين 0 و 100."))
