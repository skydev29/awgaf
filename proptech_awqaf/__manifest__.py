{
    "name": "PropTech Awqaf Management",
    "version": "15.0.1.0.0",
    "summary": "إدارة الأوقاف: الوقف (ذري/عام)، المصارف، النُظّار، الأصول الوقفية، المستفيدون، والربط التحليلي.",
    "category": "Accounting/Localizations",
    "author": "PropTech",
    "depends": ["base", "mail", "contacts", "account"],
  

        "data": [
            "security/awqaf_security.xml",
            "security/ir.model.access.csv",
            "views/waqf_views.xml",
            "views/asset_views.xml",
            "views/beneficiary_views.xml",
            "views/program_views.xml",
            "views/program_catalog_views.xml",
             "views/menus.xml",
          ],

    "application": True,
    "license": "LGPL-3",
}
