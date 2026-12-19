{
    'name': 'Quality Assurance',
    'version': '18.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Define quality checks on receipts, deliveries and purchase orders.',
    'description': """
Quality Assurance
=================

Add a lightweight quality control step to your inbound and outbound flows, so
that goods are checked before they are accepted or shipped.

Features
--------
* Quality check points with configurable stages
* Quality checks attached to purchase orders, receipts and deliveries
* Pass / fail results with a reason for rejection
* Chatter history on every check for traceability
* Dedicated security group for quality inspectors
""",
    'author': 'Cybrosys Technologies',
    'company': 'Cybrosys Techno Solutions',
    'maintainer': 'Cybrosys Technologies',
    'website': 'https://www.cybrosys.com',
    'depends': ['product', 'stock', 'purchase', 'base', 'mail'],
    'data': [
        'security/quality_security.xml',
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/purchase_order_views.xml',
        'views/quality_view.xml',
        'views/stock_view.xml',
    ],
    'images': [
        'static/description/main_screenshot.gif',
        'static/description/assets/screenshots/stage1.png',
        'static/description/assets/screenshots/stage2.png',
        'static/description/assets/screenshots/stage3.png',
        'static/description/assets/screenshots/stage4.png',
        'static/description/assets/screenshots/stage5.png',
    ],
    'price': 5.0,
    'currency': 'USD',
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False,
}
