# -*- coding: utf-8 -*-
{
    'name': "EcoSphere Dashboard",
    'summary': "OWL dashboard for the EcoSphere ESG platform",
    'description': """
Presentational OWL 2 dashboard for EcoSphere. Contains no business logic — it
reads aggregated figures through the esg.dashboard.get_data() model method that
lives in the core `ecosphere` addon, which stays installable on its own.
""",
    'author': "EcoSphere Team",
    'website': "https://github.com/007Dharmjit/EcoSphere",
    'category': 'Sustainability',
    'version': '19.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['ecosphere', 'web'],
    'data': [
        'views/esg_dashboard_action.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ecosphere_dashboard/static/src/dashboard/**/*',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
