# proptech_awqaf/models/document.py
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AwqafDocument(models.Model):
    _name = "awqaf.document"
    _description = "مستندات الوقف"
    _inherit = ["mail.thread", "mail.activity.mixin"]