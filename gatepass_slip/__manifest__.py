{
    'name': 'Gate Pass',
    'version': '18.0.1.0.0',
    'category': 'Inventory/Warehouse',
    'summary': 'Generate gate pass slips from delivery orders with driver and vehicle details.',
    'description': """
Gate Pass
=========

Generate a printable gate pass slip for every outgoing delivery, so the security
desk can verify what leaves the facility and who is driving it.

Features
--------
* Gate pass records linked to stock pickings
* Driver name, phone, vehicle number and vehicle type fields
* Sequential gate pass numbering
* PDF report ready to hand to the gatekeeper
* Works with the standard Inventory delivery flow
""",
    'author': 'Cybrosys Technologies',
    'company': 'Cybrosys Techno Solutions',
    'maintainer': 'Cybrosys Technologies',
    'website': 'https://www.cybrosys.com',
    'depends': ['base', 'stock'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/stock_picking_views.xml',
        'report/stock_picking_templates.xml',
        'report/stock_picking_reports.xml',
    ],
    'images': [
        'static/description/main_screenshot.png',
        'static/description/assets/screenshots/ss1.png',
        'static/description/assets/screenshots/ss2.png',
        'static/description/assets/screenshots/ss3.png',
        'static/description/assets/screenshots/ss4.png',
    ],
    'price': 5.0,
    'currency': 'USD',
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False,
}
