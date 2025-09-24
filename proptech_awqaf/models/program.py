from odoo import models, fields

class AwqafProgram(models.Model):
    _name = "awqaf.program"
    _description = "قاموس البرامج الوقفية"

    name = fields.Char("اسم البرنامج", required=True)
    code = fields.Char("الكود", help="رمز مختصر للبرنامج (اختياري).")
    description = fields.Char("وصف مختصر")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "unique(code)", "كود البرنامج موجود مسبقًا."),  # يُسمح بكونه فارغًا
    ]
