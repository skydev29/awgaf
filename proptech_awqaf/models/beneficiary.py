from odoo import models, fields, api

class AwqafBeneficiary(models.Model):
    _name = "awqaf.beneficiary"
    _description = "مستفيد من الوقف"

    waqf_id = fields.Many2one("awqaf.waqf", string="الوقف", required=True)
    waqf_program_id = fields.Many2one(
        "awqaf.waqf.program", string="المصرف/البرنامج", required=True,
        domain="[('waqf_id','=', waqf_id), ('active','=', True)]"
    )
    # إظهار اسم البرنامج الرئيسي للقراءة السهلة
    #program_id = fields.Many2one(related="waqf_program_id.program_id", string="البرنامج", store=False, readonly=True)
    program_id = fields.Many2one(related="waqf_program_id.program_id",string="البرنامج",store=True,readonly=True,index=True)

    partner_id = fields.Many2one("res.partner", string="المستفيد", required=True)
    notes = fields.Text("ملاحظات")

    # (اختياري) الدومين الديناميكي للمستفيدين عند الذرّي
    allowed_partner_ids = fields.Many2many("res.partner", compute="_compute_allowed_partner_ids", store=False)

    @api.depends("waqf_id", "waqf_id.waqf_type", "waqf_id.family_member_ids")
    def _compute_allowed_partner_ids(self):
        Partner = self.env["res.partner"]
        for rec in self:
            if not rec.waqf_id:
                rec.allowed_partner_ids = Partner.browse([])
            elif rec.waqf_id.waqf_type == "aam":
                rec.allowed_partner_ids = Partner.search([])
            else:
                rec.allowed_partner_ids = rec.waqf_id.family_member_ids
