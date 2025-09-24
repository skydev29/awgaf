# models/asset.py
from odoo import models, fields

class AwqafAsset(models.Model):
    _name = "awqaf.asset"
    _description = "أصل وقفي"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char("اسم الأصل", required=True, tracking=True)
    waqf_id = fields.Many2one("awqaf.waqf", string="الوقف", required=True)
    asset_type = fields.Selection([
        ("real_estate", "عقار"),
        ("cash", "نقد"),
        ("security", "أوراق مالية"),
        ("other", "أخرى"),
    ], string="نوع الأصل", default="real_estate")
    location = fields.Char("الموقع")
    status = fields.Selection([
        ("available", "متاح"),
        ("leased", "مؤجر"),
        ("under_dev", "تحت التطوير"),
        ("inactive", "غير نشط"),
    ], string="الحالة", default="available")
    analytic_account_id = fields.Many2one("account.analytic.account", string="تحليلية الأصل")
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company, required=True)
