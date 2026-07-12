# -*- coding: utf-8 -*-
{
    'name': "EcoSphere — ESG Management Platform",
    'summary': "Measure, manage and improve Environmental, Social and Governance performance",
    'description': """
EcoSphere integrates ESG directly into day-to-day ERP operations: Environmental
(emission factors, carbon accounting auto-created from purchases/expenses/fleet,
sustainability goals), Social (CSR activities, participation with proof and
approval), Governance (policies, audits, compliance issues), Gamification
(challenges, XP, auto-awarded badges, rewards, leaderboards) and per-department
E/S/G scoring rolled into a weighted overall ESG score.
""",
    'author': "EcoSphere Team",
    'website': "https://github.com/007Dharmjit/EcoSphere",
    'category': 'Sustainability',
    'version': '19.0.1.0.0',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'hr',
        'purchase',
        'hr_expense',
        'fleet',
    ],
    'data': [
        'security/ecosphere_security.xml',
        'security/ir.model.access.csv',
        'security/ecosphere_record_rules.xml',
        'data/ir_sequence_data.xml',
        'data/esg_category_data.xml',
        'data/ir_cron_data.xml',
        # views
        'views/esg_department_views.xml',
        'views/esg_category_views.xml',
        'views/esg_emission_factor_views.xml',
        'views/esg_product_profile_views.xml',
        'views/esg_goal_views.xml',
        'views/esg_carbon_transaction_views.xml',
        'views/esg_csr_activity_views.xml',
        'views/esg_participation_views.xml',
        'views/esg_challenge_views.xml',
        'views/esg_challenge_participation_views.xml',
        'views/esg_policy_views.xml',
        'views/esg_policy_acknowledgement_views.xml',
        'views/esg_audit_views.xml',
        'views/esg_compliance_issue_views.xml',
        'views/esg_badge_views.xml',
        'views/esg_reward_views.xml',
        'views/esg_reward_redemption_views.xml',
        'views/esg_department_score_views.xml',
        'views/hr_employee_views.xml',
        'views/res_config_settings_views.xml',
        'report/esg_summary_report_templates.xml',
        'report/esg_summary_report.xml',
        'views/esg_menus.xml',
        # demo-as-data so the dashboard is populated on first install
        'data/esg_demo_data.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,
}
