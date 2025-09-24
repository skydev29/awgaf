{
    'name': 'PropTech Awqaf Governance',
    'version': '15.0.1.0.0',
    'category': 'Awqaf',
    'summary': 'حوكمة الأوقاف - اللجان، الاجتماعات، القرارات والتصويت',
    'author': 'PropTech',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',


        
        
        'views/meeting_views.xml',

       'views/decision_views.xml',
       'views/committee_views.xml',

        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
}
