from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafWaqf(models.Model):
    _name = "awqaf.waqf"
    _description = "الوقف"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char("اسم الوقف", required=True, tracking=True)

    waqf_type = fields.Selection([
        ("dhurri", "وقف ذري"),
        ("aam", "وقف عام"),
    ], string="نوع الوقف", required=True, default="aam",
       help="الذري: لأفراد ذرية الواقف.\nالعام: للمنافع العامة وفق المصارف المحددة.")
    is_dhurri = fields.Boolean("ذرّي؟", compute="_compute_type_flags", store=False)
    is_aam = fields.Boolean("عام؟", compute="_compute_type_flags", store=False)

    deed_number = fields.Char("رقم الصك", tracking=True)
    deed_date   = fields.Date("تاريخ الصك")
    deed_court  = fields.Char("المحكمة")
    region      = fields.Char("المنطقة")

    # علاقات
    nazir_ids = fields.Many2many(
        "res.partner", "awqaf_waqf_nazir_rel", "waqf_id", "partner_id",
        string="النظّار/لجنة النُظّار"
    )
    family_member_ids = fields.Many2many(
        "res.partner", "awqaf_waqf_family_rel", "waqf_id", "partner_id",
        string="أفراد الأسرة (للوقف الذري)"
    )

    # التوزيعات على البرامج (جدول الربط الجديد)
    waqf_program_ids = fields.One2many(
        "awqaf.waqf.program", "waqf_id", string="مصارف الوقف/البرامج"
    )

    analytic_account_id = fields.Many2one("account.analytic.account", string="الحساب التحليلي")
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company, required=True)

  

    # مستندات (إن كنت أضفتها سابقاً)
    #document_ids = fields.One2many("awqaf.document", "waqf_id", string="مستندات الوقف")
   # document_count = fields.Integer(compute="_compute_document_count")

    _sql_constraints = [
        ("name_company_uniq", "unique(name, company_id)", "اسم الوقف موجود مسبقًا في نفس الشركة."),
    ]

    @api.depends("waqf_type")
    def _compute_type_flags(self):
        for rec in self:
            rec.is_dhurri = rec.waqf_type == "dhurri"
            rec.is_aam = rec.waqf_type == "aam"

    @api.constrains("waqf_program_ids")
    def _check_program_percentages(self):
        for rec in self:
            total = sum(rec.waqf_program_ids.mapped("allocation_percent"))
            if rec.waqf_program_ids and round(total, 4) != 100.0:
                raise ValidationError(_("مجموع نسب المصارف يجب أن يساوي 100%%. الحالي: %s") % total)

    def _compute_document_count(self):
        for rec in self:
            rec.document_count = len(rec.document_ids)

    # إن كانت لديك أزرار فتح المستندات سابقاً أبقها كما هي
    def action_open_documents(self): ...
    def action_open_documents_app(self): ...
